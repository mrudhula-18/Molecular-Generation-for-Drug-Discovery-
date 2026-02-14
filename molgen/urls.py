# molgen/urls.py
from molgen_project.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),# home page
    path("molgen-chat/",views.index,name="chat"),    
    path('generate/', views.generate, name='generate'),  # AJAX endpoint
]