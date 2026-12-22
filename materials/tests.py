from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Course, Lesson, Subscription


class MaterialsAPITests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(email="owner@example.com", password="password")
        self.other = User.objects.create_user(email="other@example.com", password="password")
        self.moderator = User.objects.create_user(email="moderator@example.com", password="password")
        self.moderator.groups.add(Group.objects.get_or_create(name="Модераторы")[0])
        self.course = Course.objects.create(title="Курс", owner=self.owner)
        self.lesson = Lesson.objects.create(
            title="Урок", course=self.course, owner=self.owner,
            video_url="https://www.youtube.com/watch?v=123",
        )
        self.lesson_list = reverse("lesson-list-create")
        self.lesson_detail = reverse("lesson-detail", args=[self.lesson.pk])
        self.course_list = reverse("course-list")
        self.course_detail = reverse("course-detail", args=[self.course.pk])
        self.toggle = reverse("subscription-toggle")

    def test_owner_lesson_crud(self):
        self.client.force_authenticate(self.owner)
        data = {"course": self.course.pk, "title": "Новый урок", "video_url": "https://youtube.com/watch?v=abc"}
        response = self.client.post(self.lesson_list, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        lesson = Lesson.objects.get(pk=response.data["id"])
        self.assertEqual(lesson.owner, self.owner)
        url = reverse("lesson-detail", args=[lesson.pk])
        self.assertEqual(self.client.get(self.lesson_list).data["count"], 2)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.put(url, data, format="json").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.patch(url, {"title": "Изменён"}, format="json").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Lesson.objects.filter(pk=lesson.pk).exists())

    def test_access_for_guest_other_and_moderator(self):
        self.assertEqual(self.client.get(self.lesson_list).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.post(self.toggle, {"course": self.course.pk}).status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.lesson_list).data["count"], 0)
        for method in (self.client.get, self.client.patch, self.client.delete):
            self.assertEqual(method(self.lesson_detail).status_code, status.HTTP_404_NOT_FOUND)
            self.assertEqual(method(self.course_detail).status_code, status.HTTP_404_NOT_FOUND)
        response = self.client.post(self.lesson_list, {"course": self.course.pk, "title": "Чужой"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.client.force_authenticate(self.moderator)
        self.assertEqual(self.client.get(self.lesson_detail).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.patch(self.lesson_detail, {"title": "Правка"}, format="json").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.patch(self.course_detail, {"title": "Правка"}, format="json").status_code, status.HTTP_200_OK)
        for url in (self.lesson_detail, self.course_detail):
            self.assertEqual(self.client.delete(url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post(self.course_list, {"title": "Курс"}, format="json").status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.post(self.lesson_list, {"course": self.course.pk, "title": "Урок"}, format="json").status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_links_are_rejected(self):
        self.client.force_authenticate(self.owner)
        for url in ("https://example.com/video", "https://youtube.com.evil.test/watch",
                    "https://youtube.com@evil.test/watch", "https://youtu.be/abc",
                    "ftp://youtube.com/video", "не ссылка"):
            with self.subTest(url=url):
                response = self.client.patch(self.lesson_detail, {"video_url": url}, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("video_url", response.data)
        for endpoint in (self.lesson_detail, self.course_detail):
            for value in ("Ссылка https://example.com", "Сайт example.org", "www.example.org"):
                with self.subTest(endpoint=endpoint, value=value):
                    response = self.client.patch(endpoint, {"description": value}, format="json")
                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn("description", response.data)
        response = self.client.patch(self.lesson_detail, {
            "video_url": "https://youtube.com/watch?v=abc",
            "description": "Видео https://www.youtube.com/watch?v=abc",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_subscription_toggle_and_course_flag(self):
        self.client.force_authenticate(self.owner)
        self.assertFalse(self.client.get(self.course_detail).data["is_subscribed"])
        response = self.client.post(self.toggle, {"course": self.course.pk}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "Подписка добавлена")
        self.assertTrue(self.client.get(self.course_detail).data["is_subscribed"])
        self.client.force_authenticate(self.moderator)
        self.assertFalse(self.client.get(self.course_detail).data["is_subscribed"])
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.toggle, {"course": self.course.pk}, format="json")
        self.assertEqual(response.data["message"], "Подписка удалена")
        self.assertFalse(Subscription.objects.filter(user=self.owner, course=self.course).exists())
        self.assertFalse(self.client.get(self.course_detail).data["is_subscribed"])

    def test_subscription_errors_and_unique_pair(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.post(self.toggle, {}, format="json").status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.post(self.toggle, {"course": 999999}, format="json").status_code, status.HTTP_404_NOT_FOUND)
        Subscription.objects.create(user=self.owner, course=self.course)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Subscription.objects.create(user=self.owner, course=self.course)

    def test_pagination_for_courses_and_lessons(self):
        for number in range(6):
            Course.objects.create(title=f"Курс {number}", owner=self.owner)
            Lesson.objects.create(title=f"Урок {number}", owner=self.owner, course=self.course)
        self.client.force_authenticate(self.owner)
        for url in (self.course_list, self.lesson_list):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.data["count"], 7)
                self.assertEqual(len(response.data["results"]), 5)
                self.assertEqual(len(self.client.get(url, {"page": 2}).data["results"]), 2)
                self.assertEqual(len(self.client.get(url, {"page_size": 100}).data["results"]), 7)
                self.assertEqual(self.client.get(url, {"page": 99}).status_code, status.HTTP_404_NOT_FOUND)

    def test_page_size_is_limited(self):
        Course.objects.bulk_create([Course(title=f"Курс {number}", owner=self.owner) for number in range(55)])
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.course_list, {"page_size": 100})
        self.assertEqual(len(response.data["results"]), 50)
