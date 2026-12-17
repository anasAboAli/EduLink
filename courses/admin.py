from django.contrib import admin
from .models import Category, Course, Lesson, Enrollment

class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 0

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "tutor", "category", "level", "price", "is_published", "created_at")
    list_filter = ("is_published", "category", "level")
    search_fields = ("title", "description", "tutor__username")
    prepopulated_fields = {"slug": ("title",)}
    inlines = (LessonInline,)

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name",)

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "enrolled_at")
    list_filter = ("enrolled_at",)
    search_fields = ("student__username", "course__title")
