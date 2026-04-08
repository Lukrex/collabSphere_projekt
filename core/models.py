from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse


class Team(models.Model):
	name = models.CharField(max_length=120, unique=True)
	description = models.TextField(blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='teams', blank=True)

	class Meta:
		ordering = ['name']

	def __str__(self):
		return self.name

	def get_absolute_url(self):
		return reverse('team-detail', args=[self.pk])


class Project(models.Model):
	class Status(models.TextChoices):
		PLANNING = 'planning', 'Planuje sa'
		IN_PROGRESS = 'in_progress', 'Prebieha'
		ON_HOLD = 'on_hold', 'Pozastaveny'
		DONE = 'done', 'Dokonceny'

	name = models.CharField(max_length=160)
	description = models.TextField(blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	due_date = models.DateField()
	status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNING)
	team = models.ForeignKey(Team, on_delete=models.SET_NULL, related_name='projects', null=True, blank=True)
	members = models.ManyToManyField(settings.AUTH_USER_MODEL, through='Membership', related_name='project_memberships_visible')

	class Meta:
		ordering = ['due_date', 'name']

	def __str__(self):
		return self.name

	def get_absolute_url(self):
		return reverse('project-detail', args=[self.pk])


class Membership(models.Model):
	class Role(models.TextChoices):
		MANAGER = 'manager', 'Manazer'
		MEMBER = 'member', 'Clen timu'

	user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='project_memberships')
	project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='memberships')
	role = models.CharField(max_length=20, choices=Role.choices, default=Role.MEMBER)
	assigned_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['project__name', 'user__username']
		constraints = [
			models.UniqueConstraint(fields=['user', 'project'], name='unique_project_membership'),
		]

	def __str__(self):
		return f'{self.user} -> {self.project} ({self.get_role_display()})'


class Task(models.Model):
	class Priority(models.TextChoices):
		LOW = 'low', 'Nizka'
		MEDIUM = 'medium', 'Stredna'
		HIGH = 'high', 'Vysoka'
		CRITICAL = 'critical', 'Kriticka'

	class Status(models.TextChoices):
		TODO = 'todo', 'Na spracovanie'
		IN_PROGRESS = 'in_progress', 'Rozpracovana'
		REVIEW = 'review', 'Na kontrolu'
		DONE = 'done', 'Hotova'

	name = models.CharField(max_length=160)
	description = models.TextField(blank=True)
	priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
	due_date = models.DateField()
	status = models.CharField(max_length=20, choices=Status.choices, default=Status.TODO)
	project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='tasks')
	assigned_to = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='assigned_tasks',
	)
	created_by = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='created_tasks',
	)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['due_date', 'name']

	def __str__(self):
		return self.name

	def get_absolute_url(self):
		return reverse('task-detail', args=[self.pk])

	def clean(self):
		super().clean()
		if self.assigned_to and self.project_id:
			is_member = Membership.objects.filter(project=self.project, user=self.assigned_to).exists()
			if not is_member:
				raise ValidationError({'assigned_to': 'Riesitel musi byt clenom projektu.'})
