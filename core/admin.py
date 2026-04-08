from django.contrib import admin

from .models import Membership, Project, Task, Team


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
	list_display = ('name', 'created_at')
	search_fields = ('name', 'description')
	filter_horizontal = ('members',)


class MembershipInline(admin.TabularInline):
	model = Membership
	extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
	list_display = ('name', 'team', 'status', 'due_date', 'created_at')
	list_filter = ('status', 'team')
	search_fields = ('name', 'description')
	inlines = [MembershipInline]


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
	list_display = ('name', 'project', 'assigned_to', 'priority', 'status', 'due_date')
	list_filter = ('priority', 'status', 'project')
	search_fields = ('name', 'description')


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
	list_display = ('user', 'project', 'role', 'assigned_at')
	list_filter = ('role',)
	search_fields = ('user__username', 'project__name')
