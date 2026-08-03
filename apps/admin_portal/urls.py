from django.urls import path
from . import views

urlpatterns = [
    # Users
    path('users/', views.AdminUserListView.as_view(), name='admin-user-list'),
    path('users/<int:pk>/', views.AdminUserDetailView.as_view(), name='admin-user-detail'),
    path('users/<int:pk>/activate/', views.AdminUserActivateView.as_view(), name='admin-user-activate'),
    path('users/<int:pk>/deactivate/', views.AdminUserDeactivateView.as_view(), name='admin-user-deactivate'),
    path('users/<int:pk>/grant-credits/', views.AdminUserGrantCreditsView.as_view(), name='admin-user-grant-credits'),

    # Free minutes quick action
    path('free-minutes/assign/', views.AdminAssignFreeMinutesView.as_view(), name='admin-free-minutes-assign'),

    # User drill-down
    path('users/<int:pk>/sessions/', views.AdminUserSessionsListView.as_view(), name='admin-user-sessions'),
    path('users/<int:pk>/intakes/', views.AdminUserIntakesListView.as_view(), name='admin-user-intakes'),
    path('users/<int:pk>/credits/', views.AdminUserCreditsListView.as_view(), name='admin-user-credits'),
    path('users/<int:pk>/mood/', views.AdminUserMoodListView.as_view(), name='admin-user-mood'),
    path('users/<int:pk>/feedback/', views.AdminUserFeedbackListView.as_view(), name='admin-user-feedback'),
    path('users/<int:pk>/profile/', views.AdminUserProfileView.as_view(), name='admin-user-profile'),
    path('users/<int:pk>/programs/', views.AdminUserProgramsListView.as_view(), name='admin-user-programs'),
    path('users/<int:pk>/apple-iap/', views.AdminUserAppleIAPListView.as_view(), name='admin-user-apple-iap'),

    # Sessions
    path('sessions/', views.AdminSessionListView.as_view(), name='admin-session-list'),
    path('sessions/<int:pk>/', views.AdminSessionDetailView.as_view(), name='admin-session-detail'),
    path('sessions/<int:pk>/hide/', views.AdminSessionHideView.as_view(), name='admin-session-hide'),
    path('sessions/<int:pk>/unhide/', views.AdminSessionUnhideView.as_view(), name='admin-session-unhide'),
    path('sessions/<int:pk>/refund/', views.AdminSessionRefundView.as_view(), name='admin-session-refund'),

    # Credits & IAP
    path('credits/transactions/', views.AdminCreditTransactionListView.as_view(), name='admin-credit-transactions'),
    path('credits/packages/', views.AdminCreditPackageListView.as_view(), name='admin-credit-package-list'),
    path('credits/packages/create/', views.AdminCreditPackageCreateView.as_view(), name='admin-credit-package-create'),
    path('credits/packages/<int:pk>/', views.AdminCreditPackageUpdateView.as_view(), name='admin-credit-package-update'),
    path('credits/packages/<int:pk>/delete/', views.AdminCreditPackageDeleteView.as_view(), name='admin-credit-package-delete'),
    path('apple-iap/', views.AdminAppleIAPListView.as_view(), name='admin-apple-iap-list'),

    # Intakes, Mood, Feedback
    path('intakes/', views.AdminIntakeListView.as_view(), name='admin-intake-list'),
    path('mood/', views.AdminMoodListView.as_view(), name='admin-mood-list'),
    path('feedback/', views.AdminFeedbackListView.as_view(), name='admin-feedback-list'),

    # Programs
    path('programs/enrollments/', views.AdminProgramEnrollmentListView.as_view(), name='admin-program-enrollment-list'),

    # Profiles
    path('profiles/', views.AdminTherapeuticProfileListView.as_view(), name='admin-profile-list'),

    # Analytics dashboard
    path('analytics/', views.AdminAnalyticsView.as_view(), name='admin-analytics'),
]
