"""
schemas/context.py

Pydantic schemas untuk LAST_FOUND context dan session management.
Context ini disimpan di Redis dan digunakan untuk resolve implicit references.

Critical Rules:
1. LAST_FOUND di-update HANYA setelah successful operation
2. TTL default = 24 jam, bisa di-extend per operation
3. Support partial context (semua fields optional kecuali session_id)
4. Context harus immutable - create new instance untuk update

Key Use Cases:
- User: "berapa biaya proyek A?" → System saves context
- User: "update jadi 5 juta" → System uses saved context (table/sheet/row/column)
- User: "bagaimana dengan proyek B?" → System keeps table/sheet, updates row
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator, root_validator
from datetime import datetime, timedelta
from enum import Enum
import json


# ============================================================================
# ENUMS
# ============================================================================

class ContextScope(str, Enum):
    """Scope level untuk context"""
    TABLE = "table"           # Context hanya table
    SHEET = "sheet"           # Context sampai sheet
    ROW = "row"               # Context sampai row
    CELL = "cell"             # Context full (sampai column)


class ContextSource(str, Enum):
    """Source yang mengupdate context"""
    USER_EXPLICIT = "user_explicit"       # User explicitly mention semua
    USER_SELECTION = "user_selection"     # User pilih dari button
    SYSTEM_INFERENCE = "system_inference"  # System infer dari previous context
    LAST_OPERATION = "last_operation"     # From last successful operation


# ============================================================================
# LAST_FOUND CONTEXT (Main Context Schema)
# ============================================================================

class LastFoundContext(BaseModel):
    """
    Main context schema yang disimpan di Redis.
    Represents "what was the last thing user was working on".
    
    Design Philosophy:
    - All fields optional except session_id (support partial context)
    - Immutable - create new instance untuk update
    - TTL-aware - track expiration
    - Versioned - etag untuk conflict detection
    
    Redis Key Pattern: "context:{session_id}"
    TTL: 24 hours default, extensible
    """
    
    # ===== Required Fields =====
    session_id: str = Field(..., description="Unique session identifier")
    
    # ===== Optional Context Fields (Hierarchical) =====
    table: Optional[str] = Field(
        None,
        description="Last accessed table name (canonical)"
    )
    
    sheet: Optional[str] = Field(
        None,
        description="Last accessed sheet name (canonical)"
    )
    
    row_key: Optional[str] = Field(
        None,
        description="Last accessed row identifier"
    )
    
    column: Optional[str] = Field(
        None,
        description="Last accessed column name (canonical)"
    )
    
    # ===== Metadata =====
    scope: ContextScope = Field(
        default=ContextScope.TABLE,
        description="Current context scope level"
    )
    
    source: ContextSource = Field(
        default=ContextSource.LAST_OPERATION,
        description="How this context was established"
    )
    
    etag: str = Field(
        default="v1",
        description="Version tag untuk optimistic locking"
    )
    
    # ===== Timestamps =====
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When context was first created"
    )
    
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Last update timestamp"
    )
    
    expires_at: Optional[datetime] = Field(
        None,
        description="Expiration timestamp (Redis TTL)"
    )
    
    # ===== Additional Context Data =====
    last_value: Optional[Any] = Field(
        None,
        description="Last retrieved/written value (untuk reference)"
    )
    
    operation_type: Optional[str] = Field(
        None,
        description="Last operation type (GET_VALUE, UPDATE_VALUE, etc)"
    )
    
    # ===== Usage Statistics =====
    access_count: int = Field(
        default=1,
        description="Number of times this context has been accessed"
    )
    
    last_intent: Optional[str] = Field(
        None,
        description="Last intent type yang menggunakan context ini"
    )
    
    @property
    def is_expired(self) -> bool:
        """Check if context has expired"""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at
    
    @property
    def ttl_seconds(self) -> Optional[int]:
        """Get remaining TTL in seconds"""
        if self.expires_at is None:
            return None
        delta = self.expires_at - datetime.utcnow()
        return max(0, int(delta.total_seconds()))
    
    @property
    def context_path(self) -> str:
        """
        Get hierarchical context path for logging/debugging.
        Example: "projects/biaya_2025/Proyek A/Juni"
        """
        parts = []
        if self.table:
            parts.append(self.table)
        if self.sheet:
            parts.append(self.sheet)
        if self.row_key:
            parts.append(self.row_key)
        if self.column:
            parts.append(self.column)
        return " / ".join(parts) if parts else "(empty)"
    
    @property
    def is_complete(self) -> bool:
        """Check if context has all required fields untuk cell access"""
        return all([self.table, self.sheet, self.row_key, self.column])
    
    def to_redis_value(self) -> str:
        """Serialize to Redis string (JSON)"""
        return self.json(exclude_none=True)
    
    @classmethod
    def from_redis_value(cls, value: str) -> "LastFoundContext":
        """Deserialize from Redis string"""
        return cls.parse_raw(value)
    
    def merge_with(
        self,
        new_context: "LastFoundContext",
        strategy: str = "override"
    ) -> "LastFoundContext":
        """
        Merge dengan context baru.
        
        Strategies:
        - "override": New values override old (default)
        - "preserve": Keep old values if new is None
        - "clear": Clear old if new is None
        """
        data = self.dict()
        new_data = new_context.dict(exclude_unset=True)
        
        if strategy == "override":
            data.update({k: v for k, v in new_data.items() if v is not None})
        elif strategy == "preserve":
            data.update({k: v for k, v in new_data.items() if k not in data or data[k] is None})
        elif strategy == "clear":
            data.update(new_data)
        
        # Update metadata
        data['updated_at'] = datetime.utcnow()
        data['access_count'] = self.access_count + 1
        data['etag'] = f"v{int(self.etag[1:]) + 1}" if self.etag.startswith('v') else "v2"
        
        return LastFoundContext(**data)
    
    @root_validator
    def validate_scope_consistency(cls, values):
        """
        Validate bahwa scope sesuai dengan filled fields.
        Auto-adjust scope based on available fields.
        """
        table = values.get('table')
        sheet = values.get('sheet')
        row_key = values.get('row_key')
        column = values.get('column')
        
        # Auto-determine scope
        if column:
            values['scope'] = ContextScope.CELL
        elif row_key:
            values['scope'] = ContextScope.ROW
        elif sheet:
            values['scope'] = ContextScope.SHEET
        elif table:
            values['scope'] = ContextScope.TABLE
        
        return values
    
    @root_validator
    def set_default_expiration(cls, values):
        """Set default expiration jika belum ada"""
        if values.get('expires_at') is None:
            values['expires_at'] = datetime.utcnow() + timedelta(hours=24)
        return values
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        json_schema_extra = {
            "example": {
                "session_id": "sess_abc123xyz",
                "table": "projects",
                "sheet": "biaya_2025",
                "row_key": "Proyek A",
                "column": "Juni",
                "scope": "cell",
                "source": "last_operation",
                "etag": "v3",
                "created_at": "2025-12-07T10:00:00Z",
                "updated_at": "2025-12-07T10:15:30Z",
                "expires_at": "2025-12-08T10:00:00Z",
                "last_value": 4000000,
                "operation_type": "GET_VALUE",
                "access_count": 3,
                "last_intent": "GET_VALUE"
            }
        }


# ============================================================================
# SESSION CONTEXT (Extended Session Info)
# ============================================================================

class SessionContext(BaseModel):
    """
    Extended session information beyond LAST_FOUND.
    Includes user preferences, history, active connections.
    
    Redis Key Pattern: "session:{session_id}"
    """
    session_id: str = Field(..., description="Session identifier")
    user_id: Optional[str] = Field(None, description="User ID (jika authenticated)")
    
    # User preferences
    preferred_table: Optional[str] = Field(
        None,
        description="User's default/preferred table"
    )
    
    language: str = Field(
        default="id",
        description="User's language preference (id/en)"
    )
    
    timezone: str = Field(
        default="Asia/Jakarta",
        description="User's timezone"
    )
    
    # Session metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_activity: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime = Field(
        default_factory=lambda: datetime.utcnow() + timedelta(hours=24)
    )
    
    # Activity tracking
    total_messages: int = Field(default=0, description="Total messages in session")
    total_operations: int = Field(default=0, description="Total successful operations")
    
    # Recent history (limited)
    recent_tables: List[str] = Field(
        default_factory=list,
        description="Recently accessed tables (max 10)"
    )
    
    recent_intents: List[str] = Field(
        default_factory=list,
        description="Recent intent types (max 20)"
    )
    
    # Flags
    is_active: bool = Field(default=True)
    is_authenticated: bool = Field(default=False)
    
    @property
    def is_expired(self) -> bool:
        return datetime.utcnow() > self.expires_at
    
    @property
    def session_duration_seconds(self) -> int:
        """Duration since session creation"""
        return int((datetime.utcnow() - self.created_at).total_seconds())
    
    def add_recent_table(self, table: str):
        """Add table to recent list (FIFO, max 10)"""
        if table in self.recent_tables:
            self.recent_tables.remove(table)
        self.recent_tables.insert(0, table)
        self.recent_tables = self.recent_tables[:10]
    
    def add_recent_intent(self, intent: str):
        """Add intent to recent list (FIFO, max 20)"""
        self.recent_intents.insert(0, intent)
        self.recent_intents = self.recent_intents[:20]
    
    def extend_ttl(self, hours: int = 24):
        """Extend session TTL"""
        self.expires_at = datetime.utcnow() + timedelta(hours=hours)
        self.last_activity = datetime.utcnow()
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# ============================================================================
# CONTEXT UPDATE REQUEST
# ============================================================================

class ContextUpdateRequest(BaseModel):
    """
    Request untuk update LAST_FOUND context.
    Used internally by API after successful operations.
    """
    session_id: str = Field(..., description="Session ID")
    
    # Fields to update (all optional)
    table: Optional[str] = None
    sheet: Optional[str] = None
    row_key: Optional[str] = None
    column: Optional[str] = None
    last_value: Optional[Any] = None
    
    # Metadata
    operation_type: Optional[str] = None
    source: ContextSource = Field(default=ContextSource.LAST_OPERATION)
    
    # TTL control
    extend_ttl_hours: Optional[int] = Field(
        None,
        description="Extend TTL by N hours (default: keep current)"
    )
    
    # Merge strategy
    merge_strategy: str = Field(
        default="override",
        description="How to merge: override/preserve/clear"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "sess_abc123",
                "table": "projects",
                "sheet": "biaya_2025",
                "row_key": "Proyek A",
                "column": "Juni",
                "last_value": 4500000,
                "operation_type": "UPDATE_VALUE",
                "source": "last_operation",
                "merge_strategy": "override"
            }
        }


# ============================================================================
# CONTEXT RETRIEVAL RESPONSE
# ============================================================================

class ContextRetrievalResponse(BaseModel):
    """
    Response when retrieving context from Redis.
    Includes status information.
    """
    found: bool = Field(..., description="Context ditemukan atau tidak")
    context: Optional[LastFoundContext] = Field(None, description="Context data")
    
    # Status info
    is_expired: bool = Field(default=False, description="Context expired")
    ttl_seconds: Optional[int] = Field(None, description="Remaining TTL")
    
    # Metadata
    message: Optional[str] = Field(None, description="Status message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "found": True,
                "context": {
                    "session_id": "sess_abc123",
                    "table": "projects",
                    "sheet": "biaya_2025",
                    "scope": "sheet"
                },
                "is_expired": False,
                "ttl_seconds": 82800,
                "message": "Context retrieved successfully"
            }
        }


# ============================================================================
# CONTEXT INJECTION (untuk LLM Prompt)
# ============================================================================

class ContextForLLM(BaseModel):
    """
    Simplified context structure untuk inject ke LLM prompt.
    Only includes relevant information, not internal metadata.
    """
    has_context: bool = Field(..., description="Whether context exists")
    
    # Context data (canonical names only)
    current_table: Optional[str] = None
    current_sheet: Optional[str] = None
    current_row: Optional[str] = None
    current_column: Optional[str] = None
    
    # Last operation hint
    last_operation: Optional[str] = None
    last_value: Optional[Any] = None
    
    # User hint message
    context_hint: str = Field(
        default="",
        description="Human-readable context untuk LLM"
    )
    
    @classmethod
    def from_last_found(cls, context: Optional[LastFoundContext]) -> "ContextForLLM":
        """Create LLM-friendly context dari LastFoundContext"""
        if context is None:
            return cls(
                has_context=False,
                context_hint="No previous context available"
            )
        
        # Build hint message
        parts = []
        if context.table:
            parts.append(f"table '{context.table}'")
        if context.sheet:
            parts.append(f"sheet '{context.sheet}'")
        if context.row_key:
            parts.append(f"row '{context.row_key}'")
        if context.column:
            parts.append(f"column '{context.column}'")
        
        hint = (
            f"User was last working on: {', '.join(parts)}" 
            if parts 
            else "No specific context"
        )
        
        return cls(
            has_context=True,
            current_table=context.table,
            current_sheet=context.sheet,
            current_row=context.row_key,
            current_column=context.column,
            last_operation=context.operation_type,
            last_value=context.last_value,
            context_hint=hint
        )
    
    class Config:
        json_schema_extra = {
            "example": {
                "has_context": True,
                "current_table": "projects",
                "current_sheet": "biaya_2025",
                "current_row": "Proyek A",
                "current_column": "Juni",
                "last_operation": "GET_VALUE",
                "last_value": 4000000,
                "context_hint": "User was last working on: table 'projects', sheet 'biaya_2025', row 'Proyek A', column 'Juni'"
            }
        }


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_empty_context(session_id: str) -> LastFoundContext:
    """Create empty context untuk new session"""
    return LastFoundContext(
        session_id=session_id,
        source=ContextSource.SYSTEM_INFERENCE
    )


def create_context_from_entities(
    session_id: str,
    entities: Dict[str, Any],
    source: ContextSource = ContextSource.LAST_OPERATION
) -> LastFoundContext:
    """
    Create context dari extracted entities.
    Helper untuk update context after successful operation.
    """
    return LastFoundContext(
        session_id=session_id,
        table=entities.get('table'),
        sheet=entities.get('sheet'),
        row_key=entities.get('row_key'),
        column=entities.get('column'),
        last_value=entities.get('value'),
        source=source
    )


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    # Enums
    "ContextScope",
    "ContextSource",
    
    # Main Models
    "LastFoundContext",
    "SessionContext",
    "ContextUpdateRequest",
    "ContextRetrievalResponse",
    "ContextForLLM",
    
    # Helpers
    "create_empty_context",
    "create_context_from_entities",
]