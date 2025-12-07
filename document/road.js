import React, { useState } from 'react';
import { CheckCircle, Circle, ChevronRight, ChevronDown, AlertCircle } from 'lucide-react';

const RoadmapApp = () => {
  const [expandedPhases, setExpandedPhases] = useState({});
  const [completedSteps, setCompletedSteps] = useState({});

  const roadmap = [
    {
      phase: "Phase 0: Foundation & Design",
      duration: "1 minggu",
      priority: "CRITICAL",
      description: "Rancang kontrak data & arsitektur core sebelum coding",
      steps: [
        {
          id: "0.1",
          title: "Define Data Contracts",
          items: [
            "Pydantic schemas untuk Intent/Entity output dari LLM",
            "LAST_FOUND schema (Redis)",
            "Metadata schema (Postgres tables)",
            "Audit log schema",
            "Button payload format specification"
          ],
          output: "📄 schemas.py + SQL migrations"
        },
        {
          id: "0.2",
          title: "Design System Prompt",
          items: [
            "System prompt template dengan strict rules",
            "Few-shot examples (minimal 10 cases)",
            "Edge cases: ambiguous, missing data, multi-step",
            "JSON schema enforcement rules"
          ],
          output: "📄 prompts/system_prompt.md + examples.json"
        },
        {
          id: "0.3",
          title: "DataController Interface Design",
          items: [
            "Abstract base class dengan method signatures",
            "Error handling conventions",
            "Return types & exceptions",
            "Optimistic locking strategy"
          ],
          output: "📄 dal/base.py (interface only, no implementation)"
        }
      ]
    },
    {
      phase: "Phase 1: Core Infrastructure",
      duration: "1 minggu",
      priority: "HIGH",
      description: "Setup environment, database, Redis, basic FastAPI",
      steps: [
        {
          id: "1.1",
          title: "Environment Setup",
          items: [
            "Docker Compose: Postgres + Redis + FastAPI skeleton",
            "Poetry/pip dependencies management",
            "Environment variables & config management",
            "Logging infrastructure (structured JSON logs)"
          ],
          output: "🐳 docker-compose.yml + Dockerfile"
        },
        {
          id: "1.2",
          title: "Database Setup",
          items: [
            "Postgres init scripts (metadata tables)",
            "SQLAlchemy models",
            "Alembic migrations setup",
            "Redis connection pool"
          ],
          output: "🗄️ Working database layer"
        },
        {
          id: "1.3",
          title: "FastAPI Skeleton",
          items: [
            "Basic app structure with /health endpoint",
            "Middleware: CORS, logging, request ID",
            "Exception handlers",
            "Basic auth stub (JWT validation later)"
          ],
          output: "🚀 Running FastAPI app"
        }
      ]
    },
    {
      phase: "Phase 2: LLM Integration (Mock First)",
      duration: "1.5 minggu",
      priority: "HIGH",
      description: "Build LLM router dengan mock, lalu integrate real OpenRouter",
      steps: [
        {
          id: "2.1",
          title: "LLMRouter dengan Mock",
          items: [
            "Interface: send_prompt() → structured JSON",
            "Mock implementation: return fixed responses",
            "Timeout & retry logic",
            "Pydantic validation pada output"
          ],
          output: "📦 llm/router.py + llm/mock.py"
        },
        {
          id: "2.2",
          title: "Integrate OpenRouter",
          items: [
            "Real HTTP client untuk OpenRouter API",
            "Model fallback sequence",
            "Response parsing & error handling",
            "Latency tracking"
          ],
          output: "🔌 llm/openrouter.py"
        },
        {
          id: "2.3",
          title: "Prompt Regression Tests",
          items: [
            "Test suite: 20+ queries dengan expected outputs",
            "Automated validation: actual vs expected JSON",
            "CI integration untuk detect drift"
          ],
          output: "✅ tests/test_llm_outputs.py"
        }
      ]
    },
    {
      phase: "Phase 3: Resolver & Metadata Layer",
      duration: "2 minggu",
      priority: "HIGH",
      description: "Multi-level search dengan fuzzy matching",
      steps: [
        {
          id: "3.1",
          title: "Metadata Management",
          items: [
            "CRUD API untuk metadata (tables, sheets, columns, synonyms)",
            "Seed script: load sample metadata",
            "Synonym resolver: alias → canonical name"
          ],
          output: "📚 metadata/service.py + seed_data.sql"
        },
        {
          id: "3.2",
          title: "Resolver Implementation",
          items: [
            "Table resolver (fuzzy match pada nama tabel)",
            "Sheet resolver (list atau fuzzy)",
            "Row resolver (exact → partial → fuzzy dengan rapidfuzz)",
            "Column resolver (synonym mapping)"
          ],
          output: "🔍 resolver/multi_level.py"
        },
        {
          id: "3.3",
          title: "Ambiguity Handler",
          items: [
            "Detect multiple matches di any level",
            "Generate button payloads (max 8 options)",
            "Parse button payload back to resolved entities"
          ],
          output: "🎛️ resolver/ambiguity.py"
        }
      ]
    },
    {
      phase: "Phase 4: Data Connectors (Start with Mock)",
      duration: "2 minggu",
      priority: "MEDIUM",
      description: "Implement DataController dengan mock data, lalu real connectors",
      steps: [
        {
          id: "4.1",
          title: "MockConnector",
          items: [
            "In-memory data structure (dict of dicts)",
            "Implement semua DAL methods",
            "Simulate etag/version untuk optimistic locking",
            "Use untuk integration tests"
          ],
          output: "🧪 dal/mock_connector.py"
        },
        {
          id: "4.2",
          title: "GoogleSheetsConnector",
          items: [
            "gspread integration dengan service account",
            "Header → column index mapping",
            "Row lookup by key column",
            "Implement read_cell & update_cell dengan retry"
          ],
          output: "📊 dal/google_sheets.py"
        },
        {
          id: "4.3",
          title: "ExcelConnector",
          items: [
            "openpyxl integration",
            "File locking strategy",
            "Sheet & cell operations",
            "Handle concurrent access"
          ],
          output: "📈 dal/excel.py"
        }
      ]
    },
    {
      phase: "Phase 5: Core API Endpoints",
      duration: "1.5 minggu",
      priority: "HIGH",
      description: "Build /api/message dan /api/selection dengan full flow",
      steps: [
        {
          id: "5.1",
          title: "Context Management (LAST_FOUND)",
          items: [
            "Redis get/set operations",
            "TTL handling (24 jam)",
            "Session management",
            "Context injection ke LLM prompt"
          ],
          output: "💾 context/redis_store.py"
        },
        {
          id: "5.2",
          title: "POST /api/message",
          items: [
            "Request validation",
            "Flow: preprocessing → LLM → resolver → DAL",
            "Ambiguity detection → return buttons",
            "Success → update LAST_FOUND → return response"
          ],
          output: "🎯 api/message.py"
        },
        {
          id: "5.3",
          title: "POST /api/selection",
          items: [
            "Parse button payload",
            "Continue from resolver (skip LLM)",
            "Execute action via DAL",
            "Update LAST_FOUND"
          ],
          output: "🎯 api/selection.py"
        }
      ]
    },
    {
      phase: "Phase 6: Audit & Conflict Handling",
      duration: "1 minggu",
      priority: "MEDIUM",
      description: "Implement audit logging dan optimistic locking conflict resolution",
      steps: [
        {
          id: "6.1",
          title: "Audit Logging",
          items: [
            "Audit log writer (append-only Postgres)",
            "Capture: actor, action, before/after values",
            "Async writing (Celery task atau thread pool)",
            "Correlation ID tracking"
          ],
          output: "📝 audit/logger.py"
        },
        {
          id: "6.2",
          title: "Conflict Resolution",
          items: [
            "Detect etag mismatch on update",
            "Return 409 dengan current value",
            "Frontend confirmation flow",
            "Force overwrite dengan explicit flag"
          ],
          output: "⚠️ dal/conflict_handler.py"
        }
      ]
    },
    {
      phase: "Phase 7: Security & Auth",
      duration: "1 minggu",
      priority: "HIGH",
      description: "Implement authentication & authorization",
      steps: [
        {
          id: "7.1",
          title: "Authentication",
          items: [
            "JWT validation middleware",
            "OAuth2/OIDC integration (Keycloak stub)",
            "Session management",
            "API key management (Vault/K8s secrets)"
          ],
          output: "🔐 auth/jwt.py"
        },
        {
          id: "7.2",
          title: "Authorization (RBAC)",
          items: [
            "Permission model: table/sheet/column level",
            "Decorator: @require_permission('read', 'table_x')",
            "Admin vs user roles",
            "Permission checks sebelum DAL operations"
          ],
          output: "🛡️ auth/rbac.py"
        }
      ]
    },
    {
      phase: "Phase 8: Testing & QA",
      duration: "1.5 minggu",
      priority: "HIGH",
      description: "Comprehensive testing di semua layer",
      steps: [
        {
          id: "8.1",
          title: "Unit Tests",
          items: [
            "Resolver logic tests (fuzzy matching)",
            "LLMRouter fallback tests",
            "Context store tests",
            "Target: 80%+ coverage"
          ],
          output: "✅ tests/unit/"
        },
        {
          id: "8.2",
          title: "Integration Tests",
          items: [
            "End-to-end flows dengan MockConnector",
            "Ambiguous query → button → selection",
            "Update dengan LAST_FOUND",
            "Conflict resolution flow"
          ],
          output: "✅ tests/integration/"
        },
        {
          id: "8.3",
          title: "Load & Security Tests",
          items: [
            "k6: concurrent updates pada same row",
            "RBAC bypass attempts",
            "SQL injection attempts",
            "Rate limiting tests"
          ],
          output: "✅ tests/load/ + tests/security/"
        }
      ]
    },
    {
      phase: "Phase 9: Observability",
      duration: "1 minggu",
      priority: "MEDIUM",
      description: "Setup monitoring, metrics, tracing",
      steps: [
        {
          id: "9.1",
          title: "Metrics & Monitoring",
          items: [
            "Prometheus metrics: request_count, latency, etc",
            "Grafana dashboards: real-time metrics",
            "Alert rules: error rate, latency spikes",
            "Model performance tracking"
          ],
          output: "📊 observability/metrics.py + dashboards/"
        },
        {
          id: "9.2",
          title: "Tracing & Logging",
          items: [
            "Jaeger integration untuk distributed tracing",
            "Structured logs dengan correlation_id",
            "Log aggregation (Loki/ELK)",
            "PII masking di logs"
          ],
          output: "🔍 observability/tracing.py"
        }
      ]
    },
    {
      phase: "Phase 10: Deployment & Production Readiness",
      duration: "2 minggu",
      priority: "HIGH",
      description: "Containerize, deploy ke K8s, CI/CD",
      steps: [
        {
          id: "10.1",
          title: "Containerization",
          items: [
            "Multi-stage Dockerfile (optimized size)",
            "Docker Compose untuk local development",
            "Health checks & graceful shutdown",
            "Image scanning (Trivy)"
          ],
          output: "🐳 Dockerfile + .dockerignore"
        },
        {
          id: "10.2",
          title: "Kubernetes Deployment",
          items: [
            "Helm chart atau K8s manifests",
            "ConfigMaps & Secrets",
            "HPA (Horizontal Pod Autoscaling)",
            "Ingress configuration"
          ],
          output: "☸️ k8s/ atau helm/"
        },
        {
          id: "10.3",
          title: "CI/CD Pipeline",
          items: [
            "GitHub Actions: build → test → scan",
            "Staging deployment automation",
            "Canary deployment (10% traffic)",
            "Rollback procedure"
          ],
          output: "🔄 .github/workflows/"
        },
        {
          id: "10.4",
          title: "Runbook & Documentation",
          items: [
            "Operational runbook (conflict handling, restore, etc)",
            "API documentation (OpenAPI/Swagger)",
            "Architecture diagrams",
            "Troubleshooting guide"
          ],
          output: "📚 docs/"
        }
      ]
    }
  ];

  const togglePhase = (phaseIndex) => {
    setExpandedPhases(prev => ({
      ...prev,
      [phaseIndex]: !prev[phaseIndex]
    }));
  };

  const toggleStep = (stepId) => {
    setCompletedSteps(prev => ({
      ...prev,
      [stepId]: !prev[stepId]
    }));
  };

  const getPriorityColor = (priority) => {
    switch(priority) {
      case 'CRITICAL': return 'bg-red-100 text-red-800 border-red-300';
      case 'HIGH': return 'bg-orange-100 text-orange-800 border-orange-300';
      case 'MEDIUM': return 'bg-blue-100 text-blue-800 border-blue-300';
      default: return 'bg-gray-100 text-gray-800 border-gray-300';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 p-6">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="bg-white rounded-lg shadow-lg p-8 mb-6">
          <h1 className="text-4xl font-bold text-slate-800 mb-3">
            Universal Data Bot
          </h1>
          <h2 className="text-2xl text-slate-600 mb-4">Development Roadmap</h2>
          <div className="flex gap-4 text-sm">
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-red-500 rounded-full"></div>
              <span>CRITICAL</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-orange-500 rounded-full"></div>
              <span>HIGH</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 bg-blue-500 rounded-full"></div>
              <span>MEDIUM</span>
            </div>
          </div>
        </div>

        {/* Prinsip Pengembangan */}
        <div className="bg-gradient-to-r from-blue-500 to-blue-600 rounded-lg shadow-lg p-6 mb-6 text-white">
          <h3 className="text-xl font-bold mb-3 flex items-center gap-2">
            <AlertCircle size={24} />
            Prinsip Pengembangan
          </h3>
          <ul className="space-y-2 text-sm">
            <li>✅ <strong>Design First, Code Later:</strong> Rancang kontrak data & interface sebelum implementasi</li>
            <li>✅ <strong>Test-Driven:</strong> Tulis test sebelum/bersamaan dengan implementation</li>
            <li>✅ <strong>Mock First, Real Later:</strong> Mock dependencies dulu untuk parallel development</li>
            <li>✅ <strong>Bottom-Up:</strong> Foundation dulu (database, schemas) baru upper layers</li>
            <li>✅ <strong>Incremental:</strong> Deploy & test tiap phase, bukan big bang di akhir</li>
          </ul>
        </div>

        {/* Timeline Overview */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <h3 className="text-xl font-bold text-slate-800 mb-4">Timeline Overview</h3>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 text-sm">
            <div className="bg-slate-50 p-3 rounded border-l-4 border-red-500">
              <div className="font-bold text-slate-700">Phase 0-1</div>
              <div className="text-slate-600">2 minggu</div>
              <div className="text-xs text-slate-500 mt-1">Foundation</div>
            </div>
            <div className="bg-slate-50 p-3 rounded border-l-4 border-orange-500">
              <div className="font-bold text-slate-700">Phase 2-3</div>
              <div className="text-slate-600">3.5 minggu</div>
              <div className="text-xs text-slate-500 mt-1">LLM & Resolver</div>
            </div>
            <div className="bg-slate-50 p-3 rounded border-l-4 border-blue-500">
              <div className="font-bold text-slate-700">Phase 4-5</div>
              <div className="text-slate-600">3.5 minggu</div>
              <div className="text-xs text-slate-500 mt-1">Connectors & API</div>
            </div>
            <div className="bg-slate-50 p-3 rounded border-l-4 border-blue-400">
              <div className="font-bold text-slate-700">Phase 6-9</div>
              <div className="text-slate-600">4.5 minggu</div>
              <div className="text-xs text-slate-500 mt-1">Security & Ops</div>
            </div>
            <div className="bg-slate-50 p-3 rounded border-l-4 border-green-500">
              <div className="font-bold text-slate-700">Phase 10</div>
              <div className="text-slate-600">2 minggu</div>
              <div className="text-xs text-slate-500 mt-1">Production</div>
            </div>
          </div>
          <div className="mt-4 text-center text-lg font-bold text-slate-700">
            Total: ~15-16 minggu (3.5-4 bulan)
          </div>
        </div>

        {/* Phases */}
        <div className="space-y-4">
          {roadmap.map((phase, phaseIndex) => (
            <div key={phaseIndex} className="bg-white rounded-lg shadow-lg overflow-hidden">
              {/* Phase Header */}
              <div 
                className="p-6 cursor-pointer hover:bg-slate-50 transition-colors"
                onClick={() => togglePhase(phaseIndex)}
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      {expandedPhases[phaseIndex] ? <ChevronDown size={24} /> : <ChevronRight size={24} />}
                      <h3 className="text-xl font-bold text-slate-800">{phase.phase}</h3>
                      <span className={`px-3 py-1 rounded-full text-xs font-semibold border ${getPriorityColor(phase.priority)}`}>
                        {phase.priority}
                      </span>
                      <span className="text-sm text-slate-500 bg-slate-100 px-3 py-1 rounded">
                        {phase.duration}
                      </span>
                    </div>
                    <p className="text-slate-600 ml-9">{phase.description}</p>
                  </div>
                </div>
              </div>

              {/* Phase Steps */}
              {expandedPhases[phaseIndex] && (
                <div className="border-t border-slate-200 bg-slate-50 p-6">
                  <div className="space-y-4">
                    {phase.steps.map((step) => (
                      <div key={step.id} className="bg-white rounded-lg border border-slate-200 p-4">
                        <div className="flex items-start gap-3">
                          <button 
                            onClick={() => toggleStep(step.id)}
                            className="mt-1 flex-shrink-0"
                          >
                            {completedSteps[step.id] ? (
                              <CheckCircle size={20} className="text-green-500" />
                            ) : (
                              <Circle size={20} className="text-slate-300" />
                            )}
                          </button>
                          <div className="flex-1">
                            <h4 className="font-bold text-slate-800 mb-2">
                              {step.id}. {step.title}
                            </h4>
                            <ul className="space-y-1 text-sm text-slate-600 mb-3">
                              {step.items.map((item, idx) => (
                                <li key={idx} className="flex items-start gap-2">
                                  <span className="text-blue-500 mt-1">▸</span>
                                  <span>{item}</span>
                                </li>
                              ))}
                            </ul>
                            <div className="bg-blue-50 border-l-4 border-blue-400 p-3 rounded">
                              <span className="text-xs font-semibold text-blue-700">OUTPUT:</span>
                              <span className="text-sm text-blue-900 ml-2">{step.output}</span>
                            </div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Next Steps */}
        <div className="bg-gradient-to-r from-green-500 to-green-600 rounded-lg shadow-lg p-6 mt-6 text-white">
          <h3 className="text-xl font-bold mb-3">🚀 Langkah Selanjutnya</h3>
          <p className="mb-3">Mulai dari <strong>Phase 0: Foundation & Design</strong></p>
          <div className="bg-white bg-opacity-20 rounded p-4 text-sm">
            <p className="font-semibold mb-2">Deliverable pertama yang akan kita buat:</p>
            <ol className="space-y-1 ml-4">
              <li>1. Pydantic schemas (Intent, LAST_FOUND, Metadata, Audit)</li>
              <li>2. System Prompt specification dengan few-shot examples</li>
              <li>3. DataController interface (abstract base class)</li>
            </ol>
          </div>
        </div>
      </div>
    </div>
  );
};

export default RoadmapApp;