from django.urls import path
from . import views

app_name = "courses"
urlpatterns = [
    path("", views.course_list, name="course_list"),
    path("favorites/", views.favorite_list, name="favorites"),
    path("favorites/<int:course_id>/toggle/", views.toggle_favorite, name="toggle_favorite"),
    path("manage/", views.tutor_course_list, name="tutor_course_list"),
    path("manage/create/", views.course_create, name="course_create"),
    path("manage/<int:course_id>/edit/", views.course_update, name="course_update"),
    path("manage/<int:course_id>/delete/", views.course_delete, name="course_delete"),
    path("manage/<int:course_id>/lessons/add/", views.lesson_create, name="lesson_create"),
    path("manage/lessons/<int:lesson_id>/edit/", views.lesson_update, name="lesson_update"),
    path("manage/lessons/<int:lesson_id>/delete/", views.lesson_delete, name="lesson_delete"),
    path("<int:course_id>/enroll/", views.enroll_course, name="enroll"),
    path("lessons/<int:lesson_id>/", views.lesson_detail, name="lesson_detail"),
    path("lessons/<int:lesson_id>/complete/", views.mark_lesson_complete, name="mark_lesson_complete"),
    path("<slug:slug>/", views.course_detail, name="course_detail"),
]
