from django.contrib import messages
from django.core.exceptions import ValidationError
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from accounts.decorators import role_required
from accounts.models import Profile
from .forms import CourseForm, LessonForm
from .models import Category, Course, Enrollment, Lesson


def approved_courses():
    return Course.objects.filter(is_published=True, tutor__profile__role=Profile.Role.TUTOR, tutor__profile__is_approved=True).select_related("category", "tutor", "tutor__profile").prefetch_related("lessons")


def course_list(request):
    courses = approved_courses()
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    level = request.GET.get("level", "").strip()
    if query:
        courses = courses.filter(title__icontains=query) | courses.filter(description__icontains=query)
    if category:
        courses = courses.filter(category__slug=category)
    if level:
        courses = courses.filter(level=level)
    paginator = Paginator(courses.distinct(), 9)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "courses/course_list.html", {
        "page_obj": page_obj,
        "categories": Category.objects.all(),
        "query": query,
        "selected_category": category,
        "selected_level": level,
        "levels": Course.Level.choices,
    })


def course_detail(request, slug):
    course = get_object_or_404(approved_courses(), slug=slug)
    enrollment = None
    if request.user.is_authenticated and getattr(request.user, "profile", None) and request.user.profile.role == Profile.Role.STUDENT:
        enrollment = Enrollment.objects.filter(student=request.user, course=course).first()
    return render(request, "courses/course_detail.html", {"course": course, "enrollment": enrollment})

@login_required
@role_required(Profile.Role.STUDENT)
def enroll_course(request, course_id):
    if request.method != "POST":
        raise PermissionDenied("Enrollment must be submitted using POST.")
    course = get_object_or_404(approved_courses(), pk=course_id)
    try:
        with transaction.atomic():
            Enrollment.objects.get_or_create(student=request.user, course=course)
    except IntegrityError:
        pass
    messages.success(request, "You are enrolled in this course.")
    return redirect("courses:course_detail", slug=course.slug)

@login_required
@role_required(Profile.Role.STUDENT)
def lesson_detail(request, lesson_id):
    lesson = get_object_or_404(Lesson.objects.select_related("course"), pk=lesson_id)
    enrollment = get_object_or_404(Enrollment, student=request.user, course=lesson.course)
    return render(request, "courses/lesson_detail.html", {"lesson": lesson, "enrollment": enrollment})

@login_required
@role_required(Profile.Role.STUDENT)
def mark_lesson_complete(request, lesson_id):
    if request.method != "POST":
        raise PermissionDenied("This action requires POST.")
    lesson = get_object_or_404(Lesson.objects.select_related("course"), pk=lesson_id)
    enrollment = get_object_or_404(Enrollment, student=request.user, course=lesson.course)
    try:
        enrollment.mark_lesson_completed(lesson)
        messages.success(request, "Lesson marked as completed.")
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    return redirect("courses:lesson_detail", lesson_id=lesson.pk)


@require_POST
def toggle_favorite(request, course_id):
    course = get_object_or_404(approved_courses(), pk=course_id)
    favorites = request.session.get("favorite_courses", [])
    course_id_str = str(course.pk)
    if course_id_str in favorites:
        favorites.remove(course_id_str)
        messages.info(request, "Course removed from favorites.")
    else:
        favorites.append(course_id_str)
        messages.success(request, "Course added to favorites.")
    request.session["favorite_courses"] = favorites
    request.session.modified = True
    referer = request.META.get("HTTP_REFERER", "")
    if referer and url_has_allowed_host_and_scheme(referer, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(referer)
    return redirect("courses:course_list")


def favorite_list(request):
    ids = request.session.get("favorite_courses", [])
    courses = approved_courses().filter(pk__in=ids)
    return render(request, "courses/favorites.html", {"courses": courses})

@role_required(Profile.Role.TUTOR)
def tutor_course_list(request):
    courses = Course.objects.filter(tutor=request.user).prefetch_related("lessons")
    return render(request, "courses/tutor_course_list.html", {"courses": courses})

@role_required(Profile.Role.TUTOR)
def course_create(request):
    form = CourseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        course = form.save(commit=False)
        course.tutor = request.user
        course.save()
        messages.success(request, "Course created successfully.")
        return redirect("courses:tutor_course_list")
    return render(request, "courses/course_form.html", {"form": form, "title": "Create course"})

@role_required(Profile.Role.TUTOR)
def course_update(request, course_id):
    course = get_object_or_404(Course, pk=course_id, tutor=request.user)
    form = CourseForm(request.POST or None, instance=course)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Course updated successfully.")
        return redirect("courses:tutor_course_list")
    return render(request, "courses/course_form.html", {"form": form, "title": "Edit course"})

@role_required(Profile.Role.TUTOR)
def course_delete(request, course_id):
    course = get_object_or_404(Course, pk=course_id, tutor=request.user)
    if request.method == "POST":
        course.delete()
        messages.success(request, "Course deleted successfully.")
        return redirect("courses:tutor_course_list")
    return render(request, "courses/confirm_delete.html", {"object": course, "cancel_url": "courses:tutor_course_list"})

@role_required(Profile.Role.TUTOR)
def lesson_create(request, course_id):
    course = get_object_or_404(Course, pk=course_id, tutor=request.user)
    form = LessonForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        lesson = form.save(commit=False)
        lesson.course = course
        try:
            lesson.save()
            messages.success(request, "Lesson added successfully.")
            return redirect("courses:tutor_course_list")
        except IntegrityError:
            form.add_error("order", "This lesson order is already used in the course.")
    return render(request, "courses/lesson_form.html", {"form": form, "course": course, "title": "Add lesson"})

@role_required(Profile.Role.TUTOR)
def lesson_update(request, lesson_id):
    lesson = get_object_or_404(Lesson, pk=lesson_id, course__tutor=request.user)
    form = LessonForm(request.POST or None, instance=lesson)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
            messages.success(request, "Lesson updated successfully.")
            return redirect("courses:tutor_course_list")
        except IntegrityError:
            form.add_error("order", "This lesson order is already used in the course.")
    return render(request, "courses/lesson_form.html", {"form": form, "course": lesson.course, "title": "Edit lesson"})

@role_required(Profile.Role.TUTOR)
def lesson_delete(request, lesson_id):
    lesson = get_object_or_404(Lesson, pk=lesson_id, course__tutor=request.user)
    course_id = lesson.course_id
    if request.method == "POST":
        lesson.delete()
        messages.success(request, "Lesson deleted successfully.")
        return redirect("courses:tutor_course_list")
    return render(request, "courses/confirm_delete.html", {"object": lesson, "cancel_url": "courses:tutor_course_list"})
