# Árbol del Proyecto

```text
├── .vscode/
│   └── settings.json
├── BackFinca/
│   ├── .env
│   ├── .gitattributes
│   ├── .gitignore
│   ├── .vscode/
│   │   └── settings.json
│   ├── CORTEX_MAP.md
│   ├── Dockerfile
│   ├── GEMINI.md
│   ├── LICENSE
│   ├── MULTI_TENANT_IMPLEMENTATION.md
│   ├── Procfile
│   ├── README.md
│   ├── add_animal_fields_count_index.sql
│   ├── add_performance_indexes.sql
│   ├── alembic.ini
│   ├── app/
│   │   ├── __init__.py
│   │   ├── api.py
│   │   ├── controllers/
│   │   │   └── treatments_controller.py
│   │   ├── extensions/
│   │   │   └── db.py
│   │   ├── middleware.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── activity_daily_agg.py
│   │   │   ├── activity_log.py
│   │   │   ├── alerts.py
│   │   │   ├── animalDiseases.py
│   │   │   ├── animalFields.py
│   │   │   ├── animal_images.py
│   │   │   ├── animals.py
│   │   │   ├── base_model.py
│   │   │   ├── breeds.py
│   │   │   ├── control.py
│   │   │   ├── diseases.py
│   │   │   ├── fields.py
│   │   │   ├── finca.py
│   │   │   ├── foodTypes.py
│   │   │   ├── geneticImprovements.py
│   │   │   ├── inventory.py
│   │   │   ├── medications.py
│   │   │   ├── push_subscription.py
│   │   │   ├── reproduction.py
│   │   │   ├── route_administration.py
│   │   │   ├── species.py
│   │   │   ├── treatment_medications.py
│   │   │   ├── treatment_vaccines.py
│   │   │   ├── treatments.py
│   │   │   ├── user.py
│   │   │   ├── user_finca.py
│   │   │   ├── vaccinations.py
│   │   │   └── vaccines.py
│   │   ├── namespaces/
│   │   │   ├── activity_namespace.py
│   │   │   ├── alerts_namespace.py
│   │   │   ├── analytics/
│   │   │   │   ├── animals.py
│   │   │   │   └── dashboard.py
│   │   │   ├── analytics_namespace.py
│   │   │   ├── analytics_namespace_backup.py
│   │   │   ├── animal_diseases_namespace.py
│   │   │   ├── animal_fields_namespace.py
│   │   │   ├── animal_images_namespace.py
│   │   │   ├── animals_namespace.py
│   │   │   ├── api_docs_namespace.py
│   │   │   ├── auth_namespace.py
│   │   │   ├── breeds_namespace.py
│   │   │   ├── control_namespace.py
│   │   │   ├── diseases_namespace.py
│   │   │   ├── exports_namespace.py
│   │   │   ├── fields_namespace.py
│   │   │   ├── fincas_namespace.py
│   │   │   ├── food_types_namespace.py
│   │   │   ├── genetic_improvements_namespace.py
│   │   │   ├── growth_namespace.py
│   │   │   ├── inventory_namespace.py
│   │   │   ├── medications_namespace.py
│   │   │   ├── multi_finca_namespace.py
│   │   │   ├── navigation_namespace.py
│   │   │   ├── public_namespace.py
│   │   │   ├── push_notifications_namespace.py
│   │   │   ├── regulatory_reports_namespace.py
│   │   │   ├── reproduction_namespace.py
│   │   │   ├── route_administration_namespace.py
│   │   │   ├── security_namespace.py
│   │   │   ├── species_namespace.py
│   │   │   ├── treatment_medications_namespace.py
│   │   │   ├── treatment_vaccines_namespace.py
│   │   │   ├── treatments_namespace.py
│   │   │   ├── user_preferences_namespace.py
│   │   │   ├── users_namespace.py
│   │   │   ├── vaccinations_namespace.py
│   │   │   └── vaccines_namespace.py
│   │   ├── services/
│   │   │   ├── alert_engine.py
│   │   │   ├── analytics/
│   │   │   │   ├── dashboard_service.py
│   │   │   │   ├── medical_service.py
│   │   │   │   └── production_service.py
│   │   │   ├── cortex_service.py
│   │   │   └── push_notification_service.py
│   │   ├── templates/
│   │   │   ├── api_docs.html
│   │   │   ├── api_tester.html
│   │   │   ├── guia_frontend.html
│   │   │   └── swagger_ui_custom.html
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── activity_logger.py
│   │       ├── analytics.py
│   │       ├── bootstrap.py
│   │       ├── cache_utils.py
│   │       ├── compression.py
│   │       ├── cors_setup.py
│   │       ├── db_optimization.py
│   │       ├── db_protector.py
│   │       ├── debug_utils.py
│   │       ├── email_service.py
│   │       ├── enum_registry.py
│   │       ├── error_handlers.py
│   │       ├── file_storage.py
│   │       ├── integrity_checker.py
│   │       ├── integrity_indexes.sql
│   │       ├── json_middleware.py
│   │       ├── json_utils.py
│   │       ├── jwt_handlers.py
│   │       ├── logging_config.py
│   │       ├── namespace_helpers.py
│   │       ├── rate_limiter.py
│   │       ├── response_handler.py
│   │       ├── safety.py
│   │       ├── security_logger.py
│   │       ├── security_middleware.py
│   │       ├── tenant_context.py
│   │       ├── token_blocklist.py
│   │       ├── tree_builder.py
│   │       ├── validators.py
│   │       └── vapid_config.py
│   ├── check_animal_images.py
│   ├── check_db_content.py
│   ├── check_env.py
│   ├── check_imports.py
│   ├── clear_cache_test.py
│   ├── clear_integrity_cache.py
│   ├── config.py
│   ├── cookies.txt
│   ├── dashboard_example.html
│   ├── dashboard_stats_perf.py
│   ├── dashboard_stats_response.json
│   ├── debug_integrity.py
│   ├── debug_search.py
│   ├── delete_performance_indexes.sql
│   ├── delete_performance_indexes_mysql.sql
│   ├── docker-compose.yaml
│   ├── docs/
│   │   ├── README.md
│   │   ├── analytics/
│   │   │   ├── ANALYTICS_API_DOCUMENTATION.md
│   │   │   ├── CAMBIOS_CALCULOS_REALES.md
│   │   │   ├── DASHBOARD_STATS_DOCUMENTATION.md
│   │   │   ├── GUIA_COMPLETA_ANALYTICS.md
│   │   │   └── RESUMEN_IMPLEMENTACION_ANALYTICS.md
│   │   ├── api-usage-guia-frontend.md
│   │   ├── backend/
│   │   │   ├── BACKEND_REQUIREMENTS_FOR_PWA.md
│   │   │   ├── GUIA_ADSO_COMPLETA.md
│   │   │   └── RECOMENDACION_ANIMAL_COUNT_FIELDS.md
│   │   ├── frontend/
│   │   │   ├── ANIMAL_IMAGES_USAGE.md
│   │   │   ├── EJEMPLOS_GRAFICOS_REACT.md
│   │   │   ├── FRONTEND_IMPLEMENTATION_GUIDE.md
│   │   │   ├── FRONTEND_INTEGRATION.md
│   │   │   ├── FRONTEND_OPTIMIZATION_GUIDE.md
│   │   │   ├── GRAFICOS_RECOMENDADOS.md
│   │   │   ├── GUIA_FRONTEND_REACT.md
│   │   │   ├── PARA_EL_FRONTEND.md
│   │   │   ├── PWA_OPTIMIZATION_GUIDE.md
│   │   │   ├── SOLUCION_IMAGENES_FRONTEND.md
│   │   │   ├── TROUBLESHOOTING_FRONTEND.md
│   │   │   └── api-usage-guide-frontend.md
│   │   ├── migrations/
│   │   │   ├── 001_add_multi_tenant.py
│   │   │   ├── 002_add_user_finca.py
│   │   │   ├── 003_add_push_subscriptions.py
│   │   │   ├── GUIA_EJECUCION_MIGRACIONES.md
│   │   │   ├── INSTRUCCIONES_MIGRACION.md
│   │   │   └── MIGRACIONES_APLICADAS.md
│   │   ├── optimization/
│   │   │   ├── DELETION_OPTIMIZATION_SUMMARY.md
│   │   │   ├── OPTIMIZATION_COMPLETE_REPORT.md
│   │   │   ├── OPTIMIZATION_QUICKSTART.md
│   │   │   ├── PERFORMANCE_IMPROVEMENTS.md
│   │   │   └── VERIFICACION_Y_MEJORAS_COMPLETAS.md
│   │   ├── overview/
│   │   │   ├── IMPLEMENTACION_COMPLETADA.md
│   │   │   ├── PASOS_INMEDIATOS.md
│   │   │   └── RESUMEN_IMPLEMENTACION.md
│   │   ├── search/
│   │   │   ├── SEARCH_DOCUMENTATION.md
│   │   │   └── SEARCH_FIX_DOCUMENTATION.md
│   │   ├── setup/
│   │   │   └── LOCAL_HTTPS.md
│   │   └── testing/
│   │       ├── CRUD_AUDIT_REPORT.md
│   │       ├── TESTING_RAPIDO.md
│   │       ├── frontend_backend_endpoint_map.json
│   │       ├── frontend_backend_endpoint_map.md
│   │       └── frontend_backend_view_audit.md
│   ├── finca (6).sql
│   ├── headers.txt
│   ├── inspect_table_schema.py
│   ├── integrity_performance_perf.py
│   ├── login.json
│   ├── login_headers.txt
│   ├── login_response.json
│   ├── pytest_output.txt
│   ├── pytest_output_2.txt
│   ├── pytest_unassign_output.txt
│   ├── pytest_unassign_output_2.txt
│   ├── pytest_unassign_output_3.txt
│   ├── pytest_unassign_output_4.txt
│   ├── pytest_unassign_output_5.txt
│   ├── pytest_unassign_output_6.txt
│   ├── refresh_headers.txt
│   ├── refresh_response.json
│   ├── repro_expired_token.py
│   ├── reproduce_validation.py
│   ├── requirements.txt
│   ├── restart_server.py
│   ├── routes.json
│   ├── run.py
│   ├── run_migration.py
│   ├── run_tests.py
│   ├── scratch/
│   │   ├── check_animal_fincas.py
│   │   ├── check_indent.py
│   │   ├── check_users.py
│   │   ├── count_animals.py
│   │   ├── reset_password.py
│   │   ├── test_api_response.py
│   │   └── visualize_indent.py
│   ├── security.log
│   ├── seed_data.py
│   ├── static/
│   │   ├── docs/
│   │   │   ├── guia-frontend-auth-flow.svg
│   │   │   └── guia-frontend-test-flow.svg
│   │   └── uploads/
│   │       └── animals/
│   │           ├── 41/
│   │           │   ├── 20260425_213647_6668de0a_unnamed.png
│   │           │   └── 20260425_213719_9daf4c67_unnamed.png
│   │           ├── 51/
│   │           ├── 52/
│   │           └── 58/
│   ├── swagger.json
│   ├── test_add_animal_to_field.py
│   ├── test_auth_password.py
│   ├── test_complete_search_fix.py
│   ├── test_crud_complete.py
│   ├── test_delete_optimizations.py
│   ├── test_deletion_workflow.py
│   ├── test_env_vapid.py
│   ├── test_error_handlers.py
│   ├── test_error_handlers_v2.py
│   ├── test_field_animals_endpoint.py
│   ├── test_field_display.py
│   ├── test_fixed_search.py
│   ├── test_integrity_checker.py
│   ├── test_integrity_checker_simple.py
│   ├── test_integrity_fix.py
│   ├── test_integrity_fix_simple.py
│   ├── test_integrity_optimizations.py
│   ├── test_integrity_unit.py
│   ├── test_logic_only.py
│   ├── test_output.txt
│   ├── test_output_add.txt
│   ├── test_search_functionality.py
│   ├── test_specific_id.py
│   ├── test_unassign_animal.py
│   ├── test_vapid_module.py
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_finca_registration_e2e.py
│   │   ├── test_multi_finca.py
│   │   ├── test_multi_tenant_rbac.py
│   │   ├── test_push_notifications.py
│   │   ├── test_regulatory_reports.py
│   │   └── test_tenant_isolation.py
│   ├── upgrade_db.py
│   ├── verify_ai_context.py
│   ├── verify_basic_query.py
│   ├── verify_generic_api.py
│   ├── verify_logging.py
│   ├── verify_namespaces.py
│   ├── verify_optimizations.py
│   ├── verify_sse_fix.py
│   └── wsgi.py
├── CLAUDE.md
├── IMPLEMENTATION_SUMMARY.md
├── MULTI_TENANT_SPEC.md
├── PROJECT_TREE.md
├── VillaLuzFront/
│   ├── .dockerignore
│   ├── .env
│   ├── .env.development
│   ├── .env.production
│   ├── .gitattributes
│   ├── .gitignore
│   ├── CORTEX_MAP.md
│   ├── Dockerfile
│   ├── GEMINI.md
│   ├── LICENSE
│   ├── README.md
│   ├── certificates/
│   │   ├── cert.crt
│   │   └── cert.key
│   ├── cookies.txt
│   ├── docker-compose.yml
│   ├── e2e/
│   │   ├── fixtures/
│   │   │   └── auth.fixture.ts
│   │   ├── index.ts
│   │   ├── pages/
│   │   │   ├── AnimalsPage.ts
│   │   │   ├── DashboardPage.ts
│   │   │   └── LoginPage.ts
│   │   └── tests/
│   │       ├── animals.spec.ts
│   │       ├── auth.spec.ts
│   │       ├── multi-finca.spec.ts
│   │       ├── offline.spec.ts
│   │       └── regulatory-reports.spec.ts
│   ├── eslint.config.js
│   ├── fix_powershell.ps1
│   ├── index.html
│   ├── jest.config.mjs
│   ├── jest.transform.cjs
│   ├── nginx.conf
│   ├── openapi.generated.json
│   ├── package-lock.json
│   ├── package.json
│   ├── playwright-tests/
│   │   ├── deep-functional.spec.ts
│   │   ├── reproduce-logout.spec.ts
│   │   └── ui-smoke.spec.ts
│   ├── playwright.config.ts
│   ├── public/
│   │   ├── apple-touch-icon-180x180.png
│   │   ├── assets/
│   │   │   └── logoSenaOrange.svg
│   │   ├── favicon.ico
│   │   ├── favicon.svg
│   │   ├── manifest.json
│   │   ├── maskable-icon-512x512.png
│   │   ├── offline.html
│   │   ├── pwa-192x192.png
│   │   ├── pwa-512x512.png
│   │   ├── pwa-64x64.png
│   │   ├── service-worker-push.js
│   │   ├── service-worker.js
│   │   └── vite.svg
│   ├── services_map.json
│   ├── setup-certs.ps1
│   ├── src/
│   │   ├── .gitignore
│   │   ├── app/
│   │   │   ├── main.tsx
│   │   │   ├── providers/
│   │   │   │   ├── AppStateContext.tsx
│   │   │   │   ├── AuthContext.ts
│   │   │   │   ├── AuthenticationContext.tsx
│   │   │   │   ├── CacheContext.tsx
│   │   │   │   ├── SidebarContext.tsx
│   │   │   │   ├── ThemeContext.tsx
│   │   │   │   └── ToastContext.tsx
│   │   │   ├── routes/
│   │   │   │   ├── AppRoutes.tsx
│   │   │   │   ├── PrivateRoutes.tsx
│   │   │   │   ├── ProtectedRoute.tsx
│   │   │   │   └── routeConfig.ts
│   │   │   └── styles/
│   │   │       ├── app.css
│   │   │       └── index.css
│   │   ├── declaration.d.ts
│   │   ├── entities/
│   │   │   ├── alert/
│   │   │   │   ├── api/
│   │   │   │   │   └── alert.service.ts
│   │   │   │   └── lib/
│   │   │   │       └── localEvaluator.ts
│   │   │   ├── animal/
│   │   │   │   ├── api/
│   │   │   │   │   ├── animal.service.ts
│   │   │   │   │   ├── animalDependencies.service.ts
│   │   │   │   │   └── animalImage.service.ts
│   │   │   │   ├── lib/
│   │   │   │   │   ├── animalHelpers.ts
│   │   │   │   │   └── animalImageUtils.ts
│   │   │   │   └── model/
│   │   │   │       ├── tree.types.ts
│   │   │   │       ├── types.ts
│   │   │   │       ├── useAnimalTreeApi.ts
│   │   │   │       ├── useAnimals.ts
│   │   │   │       ├── useDescendantsTree.ts
│   │   │   │       └── useGeneticTree.ts
│   │   │   ├── animal-disease/
│   │   │   │   ├── api/
│   │   │   │   │   └── animalDiseases.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useAnimalDiseases.ts
│   │   │   ├── animal-field/
│   │   │   │   ├── api/
│   │   │   │   │   └── animalFields.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useAnimalFields.ts
│   │   │   ├── breed/
│   │   │   │   ├── api/
│   │   │   │   │   └── breeds.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useBreeds.ts
│   │   │   ├── control/
│   │   │   │   ├── api/
│   │   │   │   │   └── control.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useControl.ts
│   │   │   ├── disease/
│   │   │   │   ├── api/
│   │   │   │   │   └── disease.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useDisease.ts
│   │   │   ├── field/
│   │   │   │   ├── api/
│   │   │   │   │   └── field.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useField.ts
│   │   │   ├── finca/
│   │   │   │   └── api/
│   │   │   │       ├── fincas.service.ts
│   │   │   │       └── multiFinca.service.ts
│   │   │   ├── food-type/
│   │   │   │   ├── api/
│   │   │   │   │   └── foodTypes.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useFoodTypes.ts
│   │   │   ├── genetic-improvement/
│   │   │   │   ├── api/
│   │   │   │   │   └── geneticImprovements.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── adminGeneticImprovements.types.ts
│   │   │   │       ├── types.ts
│   │   │   │       └── useGeneticImprovement.ts
│   │   │   ├── growth/
│   │   │   │   ├── api/
│   │   │   │   │   └── growth.service.ts
│   │   │   │   ├── index.ts
│   │   │   │   └── model/
│   │   │   │       └── types.ts
│   │   │   ├── inventory/
│   │   │   │   ├── api/
│   │   │   │   │   └── inventory.service.ts
│   │   │   │   ├── index.ts
│   │   │   │   └── model/
│   │   │   │       └── types.ts
│   │   │   ├── medication/
│   │   │   │   ├── api/
│   │   │   │   │   └── medications.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useMedication.ts
│   │   │   ├── reproduction/
│   │   │   │   ├── api/
│   │   │   │   │   └── reproduction.service.ts
│   │   │   │   ├── index.ts
│   │   │   │   └── model/
│   │   │   │       └── types.ts
│   │   │   ├── route-administration/
│   │   │   │   └── api/
│   │   │   │       └── routeAdministrations.service.ts
│   │   │   ├── species/
│   │   │   │   ├── api/
│   │   │   │   │   └── species.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useSpecies.ts
│   │   │   ├── treatment/
│   │   │   │   ├── api/
│   │   │   │   │   └── treatments.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useTreatment.ts
│   │   │   ├── treatment-medication/
│   │   │   │   ├── api/
│   │   │   │   │   └── treatmentMedication.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       ├── useTreatentMedication.ts
│   │   │   │       └── useTreatmentMedication.ts
│   │   │   ├── treatment-vaccine/
│   │   │   │   ├── api/
│   │   │   │   │   └── treatmentVaccines.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useTreatmentVaccines.ts
│   │   │   ├── user/
│   │   │   │   ├── api/
│   │   │   │   │   └── user.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useUser.ts
│   │   │   ├── vaccination/
│   │   │   │   ├── api/
│   │   │   │   │   └── vaccinations.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── types.ts
│   │   │   │       └── useVaccination.ts
│   │   │   └── vaccine/
│   │   │       ├── api/
│   │   │       │   └── vaccines.service.ts
│   │   │       └── model/
│   │   │           ├── types.ts
│   │   │           └── useVaccine.ts
│   │   ├── features/
│   │   │   ├── activity/
│   │   │   │   ├── api/
│   │   │   │   │   └── activity.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── useActivityFeed.ts
│   │   │   │       ├── useDerivedActivity.ts
│   │   │   │       └── useMyActivitySummary.ts
│   │   │   ├── analytics/
│   │   │   │   ├── api/
│   │   │   │   │   └── analytics.service.ts
│   │   │   │   ├── components/
│   │   │   │   │   └── charts/
│   │   │   │   │       ├── ComparisonChart.tsx
│   │   │   │   │       ├── DistributionChart.tsx
│   │   │   │   │       └── TrendChart.tsx
│   │   │   │   ├── hooks/
│   │   │   │   │   └── useAnalytics.ts
│   │   │   │   └── index.ts
│   │   │   ├── api-docs/
│   │   │   │   ├── api/
│   │   │   │   │   └── apiDocs.service.ts
│   │   │   │   ├── hooks/
│   │   │   │   │   └── useApiDocs.ts
│   │   │   │   └── index.ts
│   │   │   ├── auth/
│   │   │   │   ├── api/
│   │   │   │   │   └── auth.service.ts
│   │   │   │   └── model/
│   │   │   │       └── useAuth.ts
│   │   │   ├── dashboard/
│   │   │   │   ├── api/
│   │   │   │   │   └── dataPreload.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── useCompleteDashboardStats.ts
│   │   │   │       ├── useDashboardCounts.ts
│   │   │   │       └── useDataPreload.ts
│   │   │   ├── diagnostics/
│   │   │   │   └── api/
│   │   │   │       ├── dependencyCheck.service.ts
│   │   │   │       ├── routeCoverageReport.ts
│   │   │   │       └── routesCoverage.service.ts
│   │   │   ├── multi-finca/
│   │   │   │   ├── api/
│   │   │   │   │   └── multiFinca.service.ts
│   │   │   │   ├── components/
│   │   │   │   │   └── FincaSelector.tsx
│   │   │   │   ├── hooks/
│   │   │   │   │   └── useFincaSwitcher.ts
│   │   │   │   └── index.ts
│   │   │   ├── push-notifications/
│   │   │   │   ├── api/
│   │   │   │   │   └── pushNotifications.service.ts
│   │   │   │   ├── components/
│   │   │   │   │   └── NotificationPermission.tsx
│   │   │   │   ├── hooks/
│   │   │   │   │   └── usePushNotifications.ts
│   │   │   │   └── index.ts
│   │   │   ├── pwa/
│   │   │   │   ├── components/
│   │   │   │   │   └── InstallPrompt.tsx
│   │   │   │   ├── hooks/
│   │   │   │   │   └── usePWA.ts
│   │   │   │   └── index.ts
│   │   │   ├── regulatory-reports/
│   │   │   │   ├── api/
│   │   │   │   │   └── regulatoryReports.service.ts
│   │   │   │   ├── components/
│   │   │   │   │   └── ReportExporter.tsx
│   │   │   │   ├── hooks/
│   │   │   │   │   └── useRegulatoryReports.ts
│   │   │   │   └── index.ts
│   │   │   ├── reporting/
│   │   │   │   ├── api/
│   │   │   │   │   └── analytics.service.ts
│   │   │   │   └── model/
│   │   │   │       ├── analytics.types.ts
│   │   │   │       ├── useAnalytics.ts
│   │   │   │       └── useModelStats.ts
│   │   │   └── ui-ux/
│   │   │       └── index.ts
│   │   ├── lib/
│   │   │   ├── events.ts
│   │   │   └── eventsBridge.ts
│   │   ├── pages/
│   │   │   ├── analytics/
│   │   │   │   └── AnalyticsDashboardPage.tsx
│   │   │   ├── api-docs/
│   │   │   │   └── ApiDocsPage.tsx
│   │   │   ├── auth/
│   │   │   │   ├── forgot-password/
│   │   │   │   │   └── index.tsx
│   │   │   │   ├── login/
│   │   │   │   │   ├── index.test.tsx
│   │   │   │   │   └── index.tsx
│   │   │   │   ├── register-finca/
│   │   │   │   │   └── index.tsx
│   │   │   │   ├── reset-password/
│   │   │   │   │   └── index.tsx
│   │   │   │   └── signup/
│   │   │   │       └── index.tsx
│   │   │   ├── dashboard/
│   │   │   │   ├── RoleDashboardRedirect.tsx
│   │   │   │   ├── admin/
│   │   │   │   │   ├── AdminDashboard.tsx
│   │   │   │   │   ├── AdminDashboardOverview.tsx
│   │   │   │   │   ├── EnhancedUserManagement.tsx
│   │   │   │   │   ├── UserDetail.tsx
│   │   │   │   │   ├── UserHistory.tsx
│   │   │   │   │   ├── alerts/
│   │   │   │   │   │   ├── AlertConfigsPage.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── analytics/
│   │   │   │   │   │   ├── AnalyticsDashboardWrapper.tsx
│   │   │   │   │   │   ├── CustomReports.tsx
│   │   │   │   │   │   ├── DashboardExecutive.tsx
│   │   │   │   │   │   ├── FieldsPage.tsx
│   │   │   │   │   │   └── index.ts
│   │   │   │   │   ├── animalDiseases/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── animalFields/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── animals/
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── base_model/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── breeds/
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── control/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── diagnostics/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── diseases/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── fields/
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── fincas/
│   │   │   │   │   │   └── FincasAdminPage.tsx
│   │   │   │   │   ├── food-types/
│   │   │   │   │   │   ├── create.tsx
│   │   │   │   │   │   ├── edit.tsx
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── genetic_improvements/
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── growth/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── home.tsx
│   │   │   │   │   ├── inventory/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── medications/
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── reproduction/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── route_administration/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── species/
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── treatment_medications/
│   │   │   │   │   │   ├── detail.tsx
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── treatment_vaccines/
│   │   │   │   │   │   ├── detail.tsx
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── treatments/
│   │   │   │   │   │   ├── detail.tsx
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── user/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── userForm.tsx
│   │   │   │   │   ├── users/
│   │   │   │   │   │   ├── form.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── vaccinations/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   └── vaccines/
│   │   │   │   │       ├── form.tsx
│   │   │   │   │       └── index.tsx
│   │   │   │   ├── apprentice/
│   │   │   │   │   ├── ApprenticeDashboard.tsx
│   │   │   │   │   ├── animals/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── home.tsx
│   │   │   │   │   └── vaccinations/
│   │   │   │   │       └── index.tsx
│   │   │   │   ├── home.tsx
│   │   │   │   ├── index.tsx
│   │   │   │   ├── instructor/
│   │   │   │   │   ├── InstructorDashboard.tsx
│   │   │   │   │   ├── animals/
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── controls/
│   │   │   │   │   │   ├── ControlsPage.tsx
│   │   │   │   │   │   └── index.tsx
│   │   │   │   │   ├── home.tsx
│   │   │   │   │   └── treatments/
│   │   │   │   │       └── index.tsx
│   │   │   │   ├── manager/
│   │   │   │   │   └── ManagerDashboard.tsx
│   │   │   │   ├── operator/
│   │   │   │   │   └── OperatorDashboard.tsx
│   │   │   │   ├── owner/
│   │   │   │   │   └── OwnerDashboard.tsx
│   │   │   │   ├── user/
│   │   │   │   │   ├── MyFincasPage.tsx
│   │   │   │   │   ├── UserDashboard.tsx
│   │   │   │   │   └── UserProfile.tsx
│   │   │   │   └── vet/
│   │   │   │       └── VetDashboard.tsx
│   │   │   ├── errors/
│   │   │   │   ├── not-found/
│   │   │   │   │   └── index.tsx
│   │   │   │   └── unauthorized/
│   │   │   │       └── index.tsx
│   │   │   ├── landing/
│   │   │   │   ├── LandingPage.tsx
│   │   │   │   ├── index.ts
│   │   │   │   └── index.tsx
│   │   │   └── regulatory-reports/
│   │   │       └── RegulatoryReportsPage.tsx
│   │   ├── setupTests.ts
│   │   ├── shared/
│   │   │   ├── api/
│   │   │   │   ├── apiFetch.ts
│   │   │   │   ├── base-service.ts
│   │   │   │   ├── base-service.ts.bak
│   │   │   │   ├── cache/
│   │   │   │   │   ├── CacheUtils.ts
│   │   │   │   │   ├── etagStore.ts
│   │   │   │   │   ├── indexedDBCache.ts
│   │   │   │   │   └── tombstones.ts
│   │   │   │   ├── client.ts
│   │   │   │   ├── generated/
│   │   │   │   │   └── swaggerTypes.ts
│   │   │   │   ├── index.ts
│   │   │   │   ├── listExtractor.ts
│   │   │   │   ├── offline/
│   │   │   │   │   └── offlineQueue.ts
│   │   │   │   ├── pwa-client.ts
│   │   │   │   ├── responseNormalizer.ts
│   │   │   │   └── security.service.ts
│   │   │   ├── assets/
│   │   │   │   ├── landingimg1.jpg
│   │   │   │   ├── landingimg2.jpg
│   │   │   │   ├── landingimg3.jpg
│   │   │   │   ├── landingimg4.jpg
│   │   │   │   ├── landingimg5.webp
│   │   │   │   ├── landingimg6.webp
│   │   │   │   ├── logoSenaOrange.svg
│   │   │   │   └── react.svg
│   │   │   ├── config/
│   │   │   │   ├── analyticsFeatures.ts
│   │   │   │   ├── apiEndpoints.ts
│   │   │   │   ├── env.ts
│   │   │   │   └── viewport.config.ts
│   │   │   ├── constants/
│   │   │   │   ├── colorSystem.ts
│   │   │   │   └── enums.ts
│   │   │   ├── examples/
│   │   │   │   ├── JsonOptimizationDemo.tsx
│   │   │   │   ├── PWAExamples.tsx
│   │   │   │   ├── PreloadImplementationExample.tsx
│   │   │   │   └── UXEnhancementExamples.tsx
│   │   │   ├── hooks/
│   │   │   │   ├── use-toast.ts
│   │   │   │   ├── useApiState.tsx
│   │   │   │   ├── useCRUDAnimations.ts
│   │   │   │   ├── useCRUDForm.ts
│   │   │   │   ├── useExport.ts
│   │   │   │   ├── useFocusTrap.ts
│   │   │   │   ├── useForeignKeySelect.ts
│   │   │   │   ├── useGenericCRUD.tsx
│   │   │   │   ├── useGlobalViewMode.ts
│   │   │   │   ├── useJWT.ts
│   │   │   │   ├── useLazyDashboard.ts
│   │   │   │   ├── useLiveAnalytics.ts
│   │   │   │   ├── useMetadata.ts
│   │   │   │   ├── useNamespaceServices.ts
│   │   │   │   ├── useOfflineSync.ts
│   │   │   │   ├── useOnlineStatus.ts
│   │   │   │   ├── useOptimizedData.ts
│   │   │   │   ├── useOptimizedFormData.ts
│   │   │   │   ├── useOptimizedFormDataHook.ts
│   │   │   │   ├── usePWASync.ts
│   │   │   │   ├── usePerformance.ts
│   │   │   │   ├── usePerformanceMonitor.ts
│   │   │   │   ├── useResource.ts
│   │   │   │   └── useTablePipeline.ts
│   │   │   ├── i18n/
│   │   │   │   └── index.ts
│   │   │   ├── lib/
│   │   │   │   ├── cva.ts
│   │   │   │   ├── data.ts
│   │   │   │   ├── offline-db.test.ts
│   │   │   │   ├── offline-db.ts
│   │   │   │   └── utils.ts
│   │   │   ├── services/
│   │   │   │   └── routeCache.ts
│   │   │   ├── types/
│   │   │   │   ├── common.types.ts
│   │   │   │   ├── rechartsLabel.types.ts
│   │   │   │   └── sidebar.types.ts
│   │   │   ├── ui/
│   │   │   │   ├── ContextPanel.tsx
│   │   │   │   ├── Loader.tsx
│   │   │   │   ├── RequestFeedback.tsx
│   │   │   │   ├── ToastContainer.tsx
│   │   │   │   ├── accessibility/
│   │   │   │   │   └── SkipLink.tsx
│   │   │   │   ├── accordion.tsx
│   │   │   │   ├── alert-dialog.tsx
│   │   │   │   ├── alert.tsx
│   │   │   │   ├── badge.tsx
│   │   │   │   ├── button.tsx
│   │   │   │   ├── calendar.tsx
│   │   │   │   ├── card.tsx
│   │   │   │   ├── checkbox.tsx
│   │   │   │   ├── cn.ts
│   │   │   │   ├── collapsible.tsx
│   │   │   │   ├── combobox.tsx
│   │   │   │   ├── command.tsx
│   │   │   │   ├── common/
│   │   │   │   │   ├── AdminCRUDPage/
│   │   │   │   │   │   ├── CRUDForm.tsx
│   │   │   │   │   │   ├── CRUDModals.tsx
│   │   │   │   │   │   ├── CRUDPagination.tsx
│   │   │   │   │   │   ├── CRUDSearch.tsx
│   │   │   │   │   │   ├── CRUDTable.tsx
│   │   │   │   │   │   ├── CRUDToolbar.tsx
│   │   │   │   │   │   ├── OptimizedAdminCRUDPage.tsx
│   │   │   │   │   │   └── index.ts
│   │   │   │   │   ├── AdminCRUDPage.tsx
│   │   │   │   │   ├── AdvancedSearch.tsx
│   │   │   │   │   ├── AuthNotice.tsx
│   │   │   │   │   ├── AuthWrapper.tsx
│   │   │   │   │   ├── BackendStatus.tsx
│   │   │   │   │   ├── BackendStatusIndicator.tsx
│   │   │   │   │   ├── CollapsibleCard.tsx
│   │   │   │   │   ├── ConfirmDialog.tsx
│   │   │   │   │   ├── ConnectionErrorBoundary.tsx
│   │   │   │   │   ├── DataSyncIndicator.tsx
│   │   │   │   │   ├── ForeignKeyHelpers.tsx
│   │   │   │   │   ├── ForeignKeyLink.tsx
│   │   │   │   │   ├── FormValidation.tsx
│   │   │   │   │   ├── GenericModal.tsx
│   │   │   │   │   ├── HelpTooltip.tsx
│   │   │   │   │   ├── ImageManager.tsx
│   │   │   │   │   ├── LoadingScreen.tsx
│   │   │   │   │   ├── ModalStyles.tsx
│   │   │   │   │   ├── OnlineStatusIndicator.tsx
│   │   │   │   │   ├── OptimizedFormWrapper.tsx
│   │   │   │   │   ├── PWAUpdateHandler.tsx
│   │   │   │   │   ├── PageSizeSelect.tsx
│   │   │   │   │   ├── PaginationBar.tsx
│   │   │   │   │   ├── PrefetchManager.tsx
│   │   │   │   │   ├── ResultInfo.tsx
│   │   │   │   │   ├── Toolbar.tsx
│   │   │   │   │   ├── UnifiedModal.tsx
│   │   │   │   │   ├── index.ts
│   │   │   │   │   └── useForeignKeyColumn.ts
│   │   │   │   ├── dialog.tsx
│   │   │   │   ├── dropdown-menu.tsx
│   │   │   │   ├── empty-state.tsx
│   │   │   │   ├── form.tsx
│   │   │   │   ├── input.tsx
│   │   │   │   ├── label.tsx
│   │   │   │   ├── pagination.tsx
│   │   │   │   ├── popover.tsx
│   │   │   │   ├── progress.tsx
│   │   │   │   ├── scroll-area.tsx
│   │   │   │   ├── select.tsx
│   │   │   │   ├── separator.tsx
│   │   │   │   ├── skeleton.tsx
│   │   │   │   ├── spinner.tsx
│   │   │   │   ├── table.tsx
│   │   │   │   ├── tabs.tsx
│   │   │   │   ├── textarea.tsx
│   │   │   │   ├── theme-toggle/
│   │   │   │   │   └── ThemeToggle.tsx
│   │   │   │   ├── toast.tsx
│   │   │   │   ├── toaster.tsx
│   │   │   │   ├── tooltip.tsx
│   │   │   │   ├── transitions/
│   │   │   │   │   └── PageTransition.tsx
│   │   │   │   └── virtual-list/
│   │   │   │       └── VirtualList.tsx
│   │   │   └── utils/
│   │   │       ├── animalMetrics.ts
│   │   │       ├── apiHelpers.ts
│   │   │       ├── apiUnwrap.ts
│   │   │       ├── colors.ts
│   │   │       ├── cookieUtils.ts
│   │   │       ├── dataUtils.ts
│   │   │       ├── dateUtils.ts
│   │   │       ├── endpointChecker.ts
│   │   │       ├── envConfig.ts
│   │   │       ├── formValidation.ts
│   │   │       ├── formatUtils.ts
│   │   │       ├── globalSearch.ts
│   │   │       ├── jwtUtils.ts
│   │   │       ├── logger.ts
│   │   │       ├── normalization.ts
│   │   │       ├── paginationHelpers.ts
│   │   │       ├── performance.ts
│   │   │       ├── recordIdUtils.ts
│   │   │       ├── requestMonitor.ts
│   │   │       ├── testDateUtils.ts
│   │   │       ├── tokenUtils.ts
│   │   │       ├── uxEnhancementUtils.ts
│   │   │       ├── validationMessages.ts
│   │   │       ├── viewportUtils.ts
│   │   │       └── viteEnv.ts
│   │   ├── tests/
│   │   │   ├── api/
│   │   │   │   ├── animalImageService.test.ts
│   │   │   │   ├── treatmentMedication.service.test.ts
│   │   │   │   └── treatmentVaccines.service.test.ts
│   │   │   ├── mocks/
│   │   │   │   └── react-spinners.js
│   │   │   ├── providers/
│   │   │   │   └── AuthenticationContext.test.tsx
│   │   │   ├── ui/
│   │   │   │   └── treatmentsAssociationsLayout.test.tsx
│   │   │   └── widgets/
│   │   │       └── UserCard.test.tsx
│   │   ├── vite-env.d.ts
│   │   └── widgets/
│   │       ├── analytics/
│   │       │   ├── AlertCard.tsx
│   │       │   ├── AlertsPanel.tsx
│   │       │   ├── AnimalMedicalHistory.tsx
│   │       │   ├── FieldCard.tsx
│   │       │   ├── FieldDetailsModal.tsx
│   │       │   ├── KPICard.tsx
│   │       │   ├── LiveStats.tsx
│   │       │   └── index.ts
│   │       ├── dashboard/
│   │       │   ├── AdvancedReports.tsx
│   │       │   ├── AnimalActionsMenu.tsx
│   │       │   ├── AnimalHistoryModal.tsx
│   │       │   ├── AnimalMiniCard.tsx
│   │       │   ├── BreedActionsMenu.tsx
│   │       │   ├── Cards.tsx
│   │       │   ├── DashboardLayout.tsx
│   │       │   ├── DashboardSkeleton.tsx
│   │       │   ├── DashboardStatsCard.tsx
│   │       │   ├── DescendantsTreeModal.tsx
│   │       │   ├── FarmStatistics.tsx
│   │       │   ├── FieldActionsMenu.tsx
│   │       │   ├── GenericTable.tsx
│   │       │   ├── GeneticTreeModal.tsx
│   │       │   ├── GrowthChartModal.tsx
│   │       │   ├── KeyValueTable.tsx
│   │       │   ├── OptimizedDashboard.tsx
│   │       │   ├── PerformanceMonitor.tsx
│   │       │   ├── PreloadErrorHandler.tsx
│   │       │   ├── PreloadIndicators.tsx
│   │       │   ├── RoleBasedSideBar.tsx
│   │       │   ├── SecurityMetricsPanel.tsx
│   │       │   ├── Sparkline.tsx
│   │       │   ├── SpeciesActionsMenu.tsx
│   │       │   ├── StatisticsCard.tsx
│   │       │   ├── ThemeSelector.tsx
│   │       │   ├── ThemeToggle.tsx
│   │       │   ├── TreeHelpTooltip.tsx
│   │       │   ├── TreeStatusIndicator.tsx
│   │       │   ├── UserActionsMenu.tsx
│   │       │   ├── UserCard.tsx
│   │       │   ├── UserHistoryModal.tsx
│   │       │   ├── admin/
│   │       │   │   └── HistoryTable.tsx
│   │       │   ├── animals/
│   │       │   │   ├── AlertAISuggestion.tsx
│   │       │   │   ├── AlertConfigModal.tsx
│   │       │   │   ├── AlertsSection.tsx
│   │       │   │   ├── AnimalCard.tsx
│   │       │   │   ├── AnimalImageBanner.tsx
│   │       │   │   ├── AnimalImageGallery.tsx
│   │       │   │   ├── AnimalImageManager.tsx
│   │       │   │   ├── AnimalImagePreUpload.tsx
│   │       │   │   ├── AnimalImageUpload.tsx
│   │       │   │   ├── AnimalMetricsCharts.tsx
│   │       │   │   ├── AnimalModal.tsx
│   │       │   │   ├── AnimalModalContent.tsx
│   │       │   │   ├── ItemDetailModal.tsx
│   │       │   │   ├── ParentMiniCard.tsx
│   │       │   │   └── index.ts
│   │       │   ├── fields/
│   │       │   │   └── FieldAnimalsModal.tsx
│   │       │   ├── sideBar.tsx
│   │       │   ├── sidebarConfig.tsx
│   │       │   └── treatments/
│   │       │       ├── TreatmentSuppliesCards.tsx
│   │       │       ├── TreatmentSuppliesModal.tsx
│   │       │       └── TreatmentSuppliesPanel.tsx
│   │       ├── dashboard-layout/
│   │       │   ├── DashboardLayout.tsx
│   │       │   ├── Header.tsx
│   │       │   └── Sidebar.tsx
│   │       ├── feedback/
│   │       │   ├── EmptyState.tsx
│   │       │   ├── ErrorState.tsx
│   │       │   ├── Loading.tsx
│   │       │   ├── LoadingOverlay.tsx
│   │       │   ├── SkeletonTable.tsx
│   │       │   └── ToastContainer.tsx
│   │       ├── food-types/
│   │       │   └── FoodTypeForm.tsx
│   │       ├── landing/
│   │       │   ├── AboutSection.tsx
│   │       │   ├── FeatureCard.tsx
│   │       │   ├── Footer.tsx
│   │       │   ├── Gallery.tsx
│   │       │   ├── Header.tsx
│   │       │   ├── IndexSection.tsx
│   │       │   └── Layout.tsx
│   │       ├── layout/
│   │       │   ├── AppLayout.tsx
│   │       │   └── PageHeader.tsx
│   │       ├── notifications/
│   │       │   └── NotificationBell.tsx
│   │       └── sections/
│   │           └── PageSection.tsx
│   ├── tailwind.config.js
│   ├── temp_chunk.txt
│   ├── temp_fix.txt
│   ├── temp_section.txt
│   ├── tsconfig.app.json
│   ├── tsconfig.app.tsbuildinfo
│   ├── tsconfig.jest.json
│   ├── tsconfig.jest.tsbuildinfo
│   ├── tsconfig.json
│   ├── tsconfig.node.json
│   ├── tsconfig.node.tsbuildinfo
│   ├── vite.config.ts
│   ├── vite.svg
│   └── zxcvz.dyn
├── audit_and_populate.py
├── complex_workflow_audit.py
├── docs/
│   ├── ANALYTICS_DASHBOARD_GUIDE.md
│   ├── API_DOCUMENTATION_GUIDE.md
│   ├── E2E_TESTING_GUIDE.md
│   ├── MULTI_FINCA_GUIDE.md
│   ├── PERFORMANCE_OPTIMIZATION_GUIDE.md
│   ├── PUSH_NOTIFICATIONS_GUIDE.md
│   ├── PWA_GUIDE.md
│   ├── REGULATORY_REPORTS_GUIDE.md
│   └── UI_UX_IMPROVEMENTS_GUIDE.md
├── generate_tree.py
├── massive_seed_and_audit.py
├── scratch/
│   ├── check_user_1098.py
│   ├── db_audit.py
│   ├── db_data_check.py
│   ├── db_finca_check.py
│   ├── db_schema_audit.py
│   ├── db_structure_audit.py
│   ├── seed_all_admins.py
│   └── seed_user_fincas.py
└── security.log
```
