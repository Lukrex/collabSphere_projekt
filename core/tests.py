from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from .models import Membership, Project, Task


class TaskModelTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user(username='manager', password='secret123')
        self.member = User.objects.create_user(username='member', password='secret123')
        self.outsider = User.objects.create_user(username='outsider', password='secret123')
        self.project = Project.objects.create(
            name='Projekt A',
            description='Testovaci projekt',
            due_date=date.today() + timedelta(days=10),
        )
        Membership.objects.create(user=self.member, project=self.project)

    def test_task_assignment_requires_project_membership(self):
        task = Task(
            name='Validna uloha',
            project=self.project,
            due_date=date.today() + timedelta(days=2),
            assigned_to=self.outsider,
        )

        with self.assertRaises(ValidationError):
            task.full_clean()

    def test_task_api_requires_login(self):
        response = Client().get(reverse('task-api'))
        self.assertEqual(response.status_code, 302)
