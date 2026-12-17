from rest_framework import serializers
from courses.models import Course, Lesson
from tutoring.models import Booking
from tutoring.services import create_booking

class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ("id", "title", "content", "order", "video_url")

class CourseListSerializer(serializers.ModelSerializer):
    tutor_name = serializers.CharField(source="tutor.get_full_name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    lesson_count = serializers.IntegerField(source="lessons.count", read_only=True)

    class Meta:
        model = Course
        fields = ("id", "title", "slug", "description", "level", "price", "category_name", "tutor_name", "lesson_count")

class CourseDetailSerializer(CourseListSerializer):
    lessons = LessonSerializer(many=True, read_only=True)

    class Meta(CourseListSerializer.Meta):
        fields = CourseListSerializer.Meta.fields + ("lessons",)

class BookingReadSerializer(serializers.ModelSerializer):
    tutor_name = serializers.CharField(source="slot.tutor.get_full_name", read_only=True)
    session_date = serializers.DateField(source="slot.date", read_only=True)
    start_time = serializers.TimeField(source="slot.start_time", read_only=True)
    end_time = serializers.TimeField(source="slot.end_time", read_only=True)

    class Meta:
        model = Booking
        fields = ("id", "tutor_name", "session_date", "start_time", "end_time", "status", "note", "created_at")

class BookingCreateSerializer(serializers.Serializer):
    slot_id = serializers.IntegerField()
    note = serializers.CharField(required=False, allow_blank=True, max_length=2000)

    def create(self, validated_data):
        return create_booking(student=self.context["request"].user, **validated_data)
