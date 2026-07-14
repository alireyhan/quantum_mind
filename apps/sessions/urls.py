from django.urls import path
from .views import (
    SessionCreateView,
    SessionListView,
    SessionDetailView,
    SessionHideView,
    SessionUnhideView,
)

urlpatterns = [
    path('', SessionListView.as_view(), name='session-list'),
    path('create/', SessionCreateView.as_view(), name='session-create'),
    path('<int:pk>/', SessionDetailView.as_view(), name='session-detail'),
    path('<int:pk>/hide/', SessionHideView.as_view(), name='session-hide'),
    path('<int:pk>/unhide/', SessionUnhideView.as_view(), name='session-unhide'),
]
