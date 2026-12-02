"""Nexora branded engine blueprint. Only Spark is connected in this desktop phase.
Subscription gating and additional providers are intentionally not implemented here.
"""

ENGINE_CATALOG = {
    "Spark": {
        "tier": "Free",
        "purpose": "Fast everyday assistance",
        "status": "active_local",
        "provider": "Ollama",
        "model_source": "OLLAMA_MODEL",
    },
    "Core": {
        "tier": "Free",
        "purpose": "Balanced general intelligence",
        "status": "planned",
        "provider": None,
        "model_source": None,
    },
    "Insight": {
        "tier": "Plus",
        "purpose": "Advanced reasoning and research",
        "status": "planned",
        "provider": None,
        "model_source": None,
    },
    "Forge": {
        "tier": "Plus",
        "purpose": "Programming and engineering",
        "status": "planned",
        "provider": None,
        "model_source": None,
    },
    "Council": {
        "tier": "Plus Special",
        "purpose": "Parallel multi-model synthesis",
        "status": "planned",
        "provider": None,
        "model_source": None,
    },
    "Apex": {
        "tier": "Pro",
        "purpose": "Highest-capability model routing",
        "status": "planned",
        "provider": None,
        "model_source": None,
    },
}
