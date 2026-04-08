from datetime import date

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from .forms import MembershipForm, ProjectForm, TaskForm, TaskStatusForm, TeamForm
from .models import Membership, Project, Task, Team


def is_manager(user):
	return user.is_authenticated and (user.is_superuser or user.groups.filter(name='manager').exists())


def visible_projects_for(user):
	base_queryset = Project.objects.select_related('team').prefetch_related('memberships__user')
	if is_manager(user):
		return base_queryset
	return base_queryset.filter(members=user).distinct()


def visible_tasks_for(user):
	base_queryset = Task.objects.select_related('project', 'assigned_to', 'created_by', 'project__team')
	if is_manager(user):
		return base_queryset
	return base_queryset.filter(Q(project__members=user) | Q(assigned_to=user)).distinct()


def visible_teams_for(user):
	base_queryset = Team.objects.prefetch_related('members', 'projects')
	if is_manager(user):
		return base_queryset
	return base_queryset.filter(Q(members=user) | Q(projects__members=user)).distinct()


class ManagerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
	def test_func(self):
		return is_manager(self.request.user)

	def handle_no_permission(self):
		messages.error(self.request, 'Tato akcia je dostupna len pre manazera alebo admina.')
		return redirect('dashboard')


class DashboardView(LoginRequiredMixin, TemplateView):
	template_name = 'core/dashboard.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		projects = visible_projects_for(self.request.user)
		tasks = visible_tasks_for(self.request.user)
		teams = visible_teams_for(self.request.user)
		open_statuses = [Task.Status.TODO, Task.Status.IN_PROGRESS, Task.Status.REVIEW]
		context.update(
			{
				'project_count': projects.count(),
				'task_count': tasks.count(),
				'overdue_tasks': tasks.filter(status__in=open_statuses, due_date__lt=date.today()).count(),
				'team_count': teams.count(),
				'recent_projects': projects[:5],
				'upcoming_tasks': tasks.exclude(status=Task.Status.DONE)[:7],
				'is_manager': is_manager(self.request.user),
			}
		)
		return context


class TeamListView(LoginRequiredMixin, ListView):
	model = Team
	template_name = 'core/team_list.html'
	context_object_name = 'teams'

	def get_queryset(self):
		queryset = visible_teams_for(self.request.user).annotate(project_total=Count('projects', distinct=True))
		query = self.request.GET.get('q', '').strip()
		member = self.request.GET.get('member', '').strip()
		if query:
			queryset = queryset.filter(Q(name__icontains=query) | Q(description__icontains=query))
		if member:
			queryset = queryset.filter(members__id=member)
		return queryset.distinct()

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['users'] = User.objects.order_by('username')
		context['filters'] = self.request.GET
		return context


class TeamDetailView(LoginRequiredMixin, DetailView):
	template_name = 'core/team_detail.html'
	context_object_name = 'team'

	def get_queryset(self):
		return visible_teams_for(self.request.user).prefetch_related('members', 'projects')


class TeamCreateView(ManagerRequiredMixin, CreateView):
	model = Team
	form_class = TeamForm
	template_name = 'core/form.html'

	def form_valid(self, form):
		messages.success(self.request, 'Tim bol vytvoreny.')
		return super().form_valid(form)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Novy tim'
		return context


class TeamUpdateView(ManagerRequiredMixin, UpdateView):
	model = Team
	form_class = TeamForm
	template_name = 'core/form.html'

	def form_valid(self, form):
		messages.success(self.request, 'Tim bol upraveny.')
		return super().form_valid(form)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Upravit tim'
		return context


class TeamDeleteView(ManagerRequiredMixin, DeleteView):
	model = Team
	template_name = 'core/confirm_delete.html'
	success_url = reverse_lazy('team-list')


class ProjectListView(LoginRequiredMixin, ListView):
	model = Project
	template_name = 'core/project_list.html'
	context_object_name = 'projects'

	def get_queryset(self):
		queryset = visible_projects_for(self.request.user).annotate(task_total=Count('tasks', distinct=True))
		query = self.request.GET.get('q', '').strip()
		status = self.request.GET.get('status', '').strip()
		member = self.request.GET.get('member', '').strip()
		team = self.request.GET.get('team', '').strip()
		if query:
			queryset = queryset.filter(Q(name__icontains=query) | Q(description__icontains=query))
		if status:
			queryset = queryset.filter(status=status)
		if member:
			queryset = queryset.filter(members__id=member)
		if team:
			queryset = queryset.filter(team_id=team)
		return queryset.distinct()

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['users'] = User.objects.order_by('username')
		context['teams'] = Team.objects.order_by('name')
		context['status_choices'] = Project.Status.choices
		context['filters'] = self.request.GET
		return context


class ProjectDetailView(LoginRequiredMixin, DetailView):
	template_name = 'core/project_detail.html'
	context_object_name = 'project'

	def get_queryset(self):
		return visible_projects_for(self.request.user).prefetch_related('memberships__user', 'tasks__assigned_to')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['can_manage'] = is_manager(self.request.user)
		return context


class ProjectCreateView(ManagerRequiredMixin, CreateView):
	model = Project
	form_class = ProjectForm
	template_name = 'core/form.html'

	def form_valid(self, form):
		response = super().form_valid(form)
		Membership.objects.get_or_create(user=self.request.user, project=self.object, defaults={'role': Membership.Role.MANAGER})
		messages.success(self.request, 'Projekt bol vytvoreny.')
		return response

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Novy projekt'
		return context


class ProjectUpdateView(ManagerRequiredMixin, UpdateView):
	model = Project
	form_class = ProjectForm
	template_name = 'core/form.html'

	def form_valid(self, form):
		messages.success(self.request, 'Projekt bol upraveny.')
		return super().form_valid(form)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Upravit projekt'
		return context


class ProjectDeleteView(ManagerRequiredMixin, DeleteView):
	model = Project
	template_name = 'core/confirm_delete.html'
	success_url = reverse_lazy('project-list')


class MembershipCreateView(ManagerRequiredMixin, CreateView):
	model = Membership
	form_class = MembershipForm
	template_name = 'core/form.html'

	def dispatch(self, request, *args, **kwargs):
		self.project = get_object_or_404(Project, pk=kwargs['project_pk'])
		return super().dispatch(request, *args, **kwargs)

	def get_form_kwargs(self):
		kwargs = super().get_form_kwargs()
		kwargs['project'] = self.project
		return kwargs

	def form_valid(self, form):
		membership = form.save()
		if self.project.team:
			self.project.team.members.add(membership.user)
		messages.success(self.request, 'Clen bol pridany do projektu.')
		return redirect(self.project.get_absolute_url())

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = f'Pridat clena do projektu: {self.project.name}'
		return context


class MembershipDeleteView(ManagerRequiredMixin, DeleteView):
	model = Membership
	template_name = 'core/confirm_delete.html'

	def get_success_url(self):
		return self.object.project.get_absolute_url()


class TaskListView(LoginRequiredMixin, ListView):
	model = Task
	template_name = 'core/task_list.html'
	context_object_name = 'tasks'

	def get_queryset(self):
		queryset = visible_tasks_for(self.request.user)
		query = self.request.GET.get('q', '').strip()
		status = self.request.GET.get('status', '').strip()
		priority = self.request.GET.get('priority', '').strip()
		project = self.request.GET.get('project', '').strip()
		member = self.request.GET.get('member', '').strip()
		if query:
			queryset = queryset.filter(Q(name__icontains=query) | Q(description__icontains=query))
		if status:
			queryset = queryset.filter(status=status)
		if priority:
			queryset = queryset.filter(priority=priority)
		if project:
			queryset = queryset.filter(project_id=project)
		if member:
			queryset = queryset.filter(assigned_to_id=member)
		return queryset.distinct()

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['projects'] = visible_projects_for(self.request.user)
		context['users'] = User.objects.order_by('username')
		context['status_choices'] = Task.Status.choices
		context['priority_choices'] = Task.Priority.choices
		context['filters'] = self.request.GET
		return context


class TaskDetailView(LoginRequiredMixin, DetailView):
	template_name = 'core/task_detail.html'
	context_object_name = 'task'

	def get_queryset(self):
		return visible_tasks_for(self.request.user)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['can_manage'] = is_manager(self.request.user)
		context['can_update_status'] = is_manager(self.request.user) or self.object.assigned_to == self.request.user
		return context


class TaskCreateView(ManagerRequiredMixin, CreateView):
	model = Task
	form_class = TaskForm
	template_name = 'core/form.html'

	def get_initial(self):
		initial = super().get_initial()
		project_id = self.request.GET.get('project')
		if project_id:
			initial['project'] = project_id
		return initial

	def form_valid(self, form):
		form.instance.created_by = self.request.user
		messages.success(self.request, 'Uloha bola vytvorena.')
		return super().form_valid(form)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Nova uloha'
		return context


class TaskUpdateView(ManagerRequiredMixin, UpdateView):
	model = Task
	form_class = TaskForm
	template_name = 'core/form.html'

	def form_valid(self, form):
		messages.success(self.request, 'Uloha bola upravena.')
		return super().form_valid(form)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Upravit ulohu'
		return context


class TaskDeleteView(ManagerRequiredMixin, DeleteView):
	model = Task
	template_name = 'core/confirm_delete.html'
	success_url = reverse_lazy('task-list')


class TaskStatusUpdateView(LoginRequiredMixin, UpdateView):
	model = Task
	form_class = TaskStatusForm
	template_name = 'core/form.html'

	def get_queryset(self):
		queryset = visible_tasks_for(self.request.user)
		if is_manager(self.request.user):
			return queryset
		return queryset.filter(assigned_to=self.request.user)

	def form_valid(self, form):
		messages.success(self.request, 'Stav ulohy bol zmeneny.')
		return super().form_valid(form)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = f'Zmenit stav: {self.object.name}'
		return context


class TaskApiView(LoginRequiredMixin, View):
	def get(self, request, *args, **kwargs):
		queryset = visible_tasks_for(request.user)
		status = request.GET.get('status')
		priority = request.GET.get('priority')
		project = request.GET.get('project')
		member = request.GET.get('member')
		if status:
			queryset = queryset.filter(status=status)
		if priority:
			queryset = queryset.filter(priority=priority)
		if project:
			queryset = queryset.filter(project_id=project)
		if member:
			queryset = queryset.filter(assigned_to_id=member)
		return JsonResponse(
			{
				'results': list(
					queryset.values(
						'id',
						'name',
						'priority',
						'status',
						'due_date',
						'project__name',
						'assigned_to__username',
					)
				)
			}
		)


class ProfileRedirectView(LoginRequiredMixin, View):
	def get(self, request, *args, **kwargs):
		return redirect('dashboard')
