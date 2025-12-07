"""
schemas/intent.py

Pydantic schemas untuk LLM Intent & Entity extraction.
Ini adalah contract data antara LLM (OpenRouter) dan backend.

Critical Rules:
1. LLM MUST return JSON yang match dengan IntentResponse schema
2. Confidence < threshold → trigger clarification
3. Missing fields non-empty → trigger clarification
4. Semua enum values harus explicit untuk prompt engineering
"""

from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field, validator, root_validator
from datetime import datetime
from enum import Enum


# ============================================================================
# ENUMS - Intent Types
# ============================================================================

class IntentType(str, Enum):
    """
    Intent types yang bisa dikenali sistem.
    Harus sync dengan system prompt few-shot examples.
    """
    # Read operations
    GET_VALUE = "GET_VALUE"           # Ambil satu cell value
    GET_ROW = "GET_ROW"               # Ambil satu row lengkap
    GET_COLUMN = "GET_COLUMN"         # Ambil satu column lengkap
    GET_SHEET = "GET_SHEET"           # Ambil seluruh sheet
    SEARCH = "SEARCH"                 # Search dengan filter/condition
    
    # Write operations
    UPDATE_VALUE = "UPDATE_VALUE"     # Update single cell
    UPDATE_ROW = "UPDATE_ROW"         # Update multiple cells dalam row
    APPEND_ROW = "APPEND_ROW"         # Tambah row baru
    DELETE_ROW = "DELETE_ROW"         # Hapus row
    
    # Sheet operations
    CREATE_SHEET = "CREATE_SHEET"     # Buat sheet baru
    DELETE_SHEET = "DELETE_SHEET"     # Hapus sheet
    COPY_SHEET = "COPY_SHEET"         # Copy sheet
    
    # Special operations
    CALCULATE = "CALCULATE"           # Perhitungan (sum, avg, etc)
    COMPARE = "COMPARE"               # Bandingkan values
    AGGREGATE = "AGGREGATE"           # Group by + aggregate
    
    # Meta operations
    CLARIFY = "CLARIFY"               # Butuh klarifikasi user
    UNKNOWN = "UNKNOWN"               # Tidak bisa dikenali


class EntityType(str, Enum):
    """Entity types yang bisa diekstrak dari user prompt"""
    TABLE = "table"
    SHEET = "sheet"
    ROW_KEY = "row_key"
    COLUMN = "column"
    VALUE = "value"
    FILTER = "filter"
    DATE = "date"
    NUMERIC = "numeric"


class ConfidenceLevel(str, Enum):
    """Confidence level untuk decision making"""
    HIGH = "high"      # >= 0.85 - langsung execute
    MEDIUM = "medium"  # 0.60 - 0.84 - execute dengan logging extra
    LOW = "low"        # < 0.60 - trigger clarification
    

# ============================================================================
# ENTITY EXTRACTION
# ============================================================================

class Entity(BaseModel):
    """
    Representasi satu entity yang diekstrak dari prompt.
    
    Examples:
    - Entity(type="table", value="projects", confidence=0.95, original="proyek")
    - Entity(type="column", value="Juni", confidence=0.88, original="bulan juni")
    """
    type: EntityType = Field(..., description="Tipe entity")
    value: str = Field(..., description="Normalized value (canonical form)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Extraction confidence")
    original: Optional[str] = Field(None, description="Original text dari prompt")
    
    # Untuk ambiguous entities
    alternatives: Optional[List[str]] = Field(
        default=None,
        description="Alternative values jika ada ambiguity"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "type": "column",
                "value": "Juni",
                "confidence": 0.88,
                "original": "bulan juni",
                "alternatives": ["Jun", "June"]
            }
        }


class EntityCollection(BaseModel):
    """
    Collection of extracted entities, grouped by type.
    Memudahkan resolver untuk lookup.
    """
    table: Optional[str] = Field(None, description="Table name (canonical)")
    sheet: Optional[str] = Field(None, description="Sheet name (canonical)")
    row_key: Optional[str] = Field(None, description="Row identifier")
    column: Optional[str] = Field(None, description="Column name (canonical)")
    value: Optional[Any] = Field(None, description="Value untuk write ops")
    
    # Additional fields untuk complex queries
    filters: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Filter conditions untuk SEARCH/AGGREGATE"
    )
    date_range: Optional[Dict[str, str]] = Field(
        default=None,
        description="Date range untuk queries: {start: ISO8601, end: ISO8601}"
    )
    aggregation: Optional[Dict[str, str]] = Field(
        default=None,
        description="Aggregation spec: {function: 'sum', column: 'nilai'}"
    )
    
    @validator('value')
    def validate_value_type(cls, v):
        """Ensure value is JSON-serializable"""
        if v is not None:
            # Convert to appropriate type
            if isinstance(v, (str, int, float, bool)):
                return v
            # For complex types, convert to string
            return str(v)
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "table": "projects",
                "sheet": "biaya_2025",
                "row_key": "Proyek A",
                "column": "Juni",
                "value": None
            }
        }


# ============================================================================
# INTENT REQUEST (TO LLM)
# ============================================================================

class IntentRequest(BaseModel):
    """
    Request yang dikirim ke LLM untuk intent extraction.
    Includes context dari LAST_FOUND untuk implicit reference resolution.
    """
    prompt: str = Field(..., description="User's natural language input")
    session_id: str = Field(..., description="Session ID untuk tracking")
    
    # Context from LAST_FOUND (optional)
    context: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Previous context untuk resolve implicit references"
    )
    
    # Metadata hints untuk assist LLM
    available_tables: Optional[List[str]] = Field(
        default=None,
        description="List of table names yang available"
    )
    active_table: Optional[str] = Field(
        default=None,
        description="Currently active table"
    )
    
    # Additional flags
    force_clarification: bool = Field(
        default=False,
        description="Force LLM to ask for clarification"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "prompt": "berapa total biaya proyek A bulan juni?",
                "session_id": "sess_abc123",
                "context": {
                    "table": "projects",
                    "sheet": "biaya_2025"
                },
                "available_tables": ["projects", "inventory", "sales"],
                "active_table": "projects"
            }
        }


# ============================================================================
# INTENT RESPONSE (FROM LLM)
# ============================================================================

class IntentResponse(BaseModel):
    """
    Structured response dari LLM.
    Ini adalah OUTPUT FORMAT yang MUST diikuti oleh LLM.
    
    CRITICAL: LLM prompt engineering harus enforce schema ini dengan strict rules.
    """
    intent: IntentType = Field(..., description="Detected intent type")
    
    entities: EntityCollection = Field(
        ...,
        description="Extracted entities dalam canonical form"
    )
    
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Overall confidence score (weighted dari entity confidences)"
    )
    
    # Missing or ambiguous fields
    missing: List[str] = Field(
        default_factory=list,
        description="List of required entities yang missing (trigger clarification)"
    )
    
    ambiguous: Optional[Dict[str, List[str]]] = Field(
        default=None,
        description="Ambiguous entities dengan alternatives: {field: [option1, option2]}"
    )
    
    # Clarification request
    clarification_question: Optional[str] = Field(
        default=None,
        description="Human-readable question untuk user jika perlu klarifikasi"
    )
    
    # Reasoning (optional, untuk debugging/logging)
    reasoning: Optional[str] = Field(
        default=None,
        description="LLM's reasoning process (untuk audit/debug)"
    )
    
    # Metadata
    model_used: Optional[str] = Field(
        default=None,
        description="Model name yang digunakan (untuk tracking)"
    )
    
    processing_time_ms: Optional[int] = Field(
        default=None,
        description="LLM processing time"
    )
    
    @property
    def confidence_level(self) -> ConfidenceLevel:
        """Calculate confidence level dari confidence score"""
        if self.confidence >= 0.85:
            return ConfidenceLevel.HIGH
        elif self.confidence >= 0.60:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    @property
    def needs_clarification(self) -> bool:
        """Check if clarification is needed"""
        return (
            self.intent == IntentType.CLARIFY or
            len(self.missing) > 0 or
            self.confidence < 0.60 or
            (self.ambiguous and len(self.ambiguous) > 0)
        )
    
    @property
    def is_write_operation(self) -> bool:
        """Check if this is a write operation (untuk audit log)"""
        write_intents = {
            IntentType.UPDATE_VALUE,
            IntentType.UPDATE_ROW,
            IntentType.APPEND_ROW,
            IntentType.DELETE_ROW,
            IntentType.CREATE_SHEET,
            IntentType.DELETE_SHEET,
        }
        return self.intent in write_intents
    
    @root_validator
    def validate_missing_vs_clarification(cls, values):
        """
        Validate consistency antara missing fields dan clarification.
        Jika ada missing, harus ada clarification_question.
        """
        missing = values.get('missing', [])
        clarification = values.get('clarification_question')
        
        if len(missing) > 0 and not clarification:
            # Auto-generate clarification if LLM didn't provide
            missing_str = ", ".join(missing)
            values['clarification_question'] = (
                f"Informasi berikut belum lengkap: {missing_str}. "
                f"Mohon berikan detail lebih lanjut."
            )
        
        return values
    
    class Config:
        json_schema_extra = {
            "example": {
                "intent": "GET_VALUE",
                "entities": {
                    "table": "projects",
                    "sheet": "biaya_2025",
                    "row_key": "Proyek A",
                    "column": "Juni"
                },
                "confidence": 0.92,
                "missing": [],
                "ambiguous": None,
                "clarification_question": None,
                "reasoning": "User asks for specific cell value with clear references",
                "model_used": "meta-llama/llama-3.3-70b-instruct",
                "processing_time_ms": 1250
            }
        }


# ============================================================================
# VALIDATION RESULT
# ============================================================================

class IntentValidationResult(BaseModel):
    """
    Result dari validasi IntentResponse di backend.
    Digunakan untuk validate bahwa LLM output memenuhi business rules.
    """
    is_valid: bool = Field(..., description="Apakah intent valid")
    
    errors: List[str] = Field(
        default_factory=list,
        description="Validation errors"
    )
    
    warnings: List[str] = Field(
        default_factory=list,
        description="Validation warnings (tidak blocking)"
    )
    
    # Suggested action
    suggested_action: Literal["proceed", "clarify", "retry_llm", "reject"] = Field(
        ...,
        description="Recommended action based on validation"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "is_valid": True,
                "errors": [],
                "warnings": ["Low confidence on table name"],
                "suggested_action": "proceed"
            }
        }


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_clarification_intent(
    question: str,
    missing_fields: List[str],
    session_id: str
) -> IntentResponse:
    """
    Helper function untuk create clarification intent.
    Digunakan ketika LLM tidak bisa extract entities dengan confidence tinggi.
    """
    return IntentResponse(
        intent=IntentType.CLARIFY,
        entities=EntityCollection(),
        confidence=0.0,
        missing=missing_fields,
        clarification_question=question
    )


def validate_intent_for_operation(intent: IntentResponse) -> IntentValidationResult:
    """
    Validate intent sebelum execution.
    Business rules validation di backend (safety net untuk LLM output).
    
    Rules:
    1. Write operations harus punya confidence >= 0.70
    2. DELETE operations harus punya confidence >= 0.85
    3. Tidak ada missing fields untuk execute
    """
    errors = []
    warnings = []
    
    # Check missing fields
    if intent.missing:
        errors.append(f"Missing required fields: {', '.join(intent.missing)}")
    
    # Check confidence untuk write operations
    if intent.is_write_operation:
        if intent.confidence < 0.70:
            errors.append(
                f"Write operation requires confidence >= 0.70, got {intent.confidence:.2f}"
            )
        
        # Extra strict untuk DELETE
        if intent.intent in [IntentType.DELETE_ROW, IntentType.DELETE_SHEET]:
            if intent.confidence < 0.85:
                errors.append(
                    f"Delete operation requires confidence >= 0.85, got {intent.confidence:.2f}"
                )
    
    # Check confidence level
    if intent.confidence < 0.60:
        errors.append("Overall confidence too low, clarification needed")
    elif intent.confidence < 0.85:
        warnings.append(f"Medium confidence ({intent.confidence:.2f}), proceed with caution")
    
    # Determine action
    if errors:
        suggested_action = "clarify" if intent.missing else "retry_llm"
    elif intent.needs_clarification:
        suggested_action = "clarify"
    else:
        suggested_action = "proceed"
    
    return IntentValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        suggested_action=suggested_action
    )


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    # Enums
    "IntentType",
    "EntityType",
    "ConfidenceLevel",
    
    # Models
    "Entity",
    "EntityCollection",
    "IntentRequest",
    "IntentResponse",
    "IntentValidationResult",
    
    # Helpers
    "create_clarification_intent",
    "validate_intent_for_operation",
]