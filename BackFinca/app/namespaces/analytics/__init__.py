# Analytics sub-namespaces
# Cada módulo registra sus rutas en su propio namespace.
# api.py importa y registra cada uno individualmente.
#
# Estructura:
#   dashboard.py     → /analytics/dashboard/*  (dashboard_ns)
#   animals.py       → /analytics/animals/*    (analytics_animals_ns)
#   alerts.py        → /analytics/alerts/*     (alerts_analytics_ns)
#   production.py    → /analytics/production/* (production_ns)
#   health.py        → /analytics/health/*     (health_analytics_ns)
#   ai_insights.py   → /analytics/ai/*         (ai_ns)
#   predictions.py   → /analytics/predictions/*(predictions_ns)
#   live.py          → /analytics/live/*       (live_ns)
#   _helpers.py      → funciones matemáticas compartidas (sin namespace)
