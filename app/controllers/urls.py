from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("app.controllers.api_urls")),
    path("", include("app.controllers.web_urls")),
]
