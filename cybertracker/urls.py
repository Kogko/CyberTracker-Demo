from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('news.api.urls')),
    path('', include('news.urls')),
    path('news/', include(('news.urls', 'news'), namespace='news_alt')),
]
