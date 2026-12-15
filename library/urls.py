from django.urls import include, path
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from . import views


class LibrarySwaggerView(SpectacularSwaggerView):
    template_name = 'swagger_ui.html'


router = DefaultRouter()
router.register('categories', views.CategoryViewSet, basename='category')
router.register('authors', views.AuthorViewSet, basename='author')
router.register('books', views.BookViewSet, basename='book')
router.register('readers', views.ReaderViewSet, basename='reader')
router.register('loans', views.LoanViewSet, basename='loan')

urlpatterns = [
    path('api/', include(router.urls)),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('swagger/', LibrarySwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]
