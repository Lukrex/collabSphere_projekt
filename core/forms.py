from django import forms
from django.contrib.auth.models import User

from .models import Membership, Project, Task, Team


class DateInput(forms.DateInput):
    input_type = 'date'


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ['name', 'description', 'members']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'members': forms.CheckboxSelectMultiple(),
        }


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['name', 'description', 'due_date', 'status', 'team']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'due_date': DateInput(),
        }


class MembershipForm(forms.ModelForm):
    class Meta:
        model = Membership
        fields = ['user', 'role']

    def __init__(self, *args, project=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.project = project
        queryset = User.objects.order_by('username')
        if project is not None:
            queryset = queryset.exclude(project_memberships__project=project)
        self.fields['user'].queryset = queryset

    def save(self, commit=True):
        membership = super().save(commit=False)
        membership.project = self.project
        if commit:
            membership.save()
        return membership


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['name', 'description', 'priority', 'due_date', 'status', 'project', 'assigned_to']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'due_date': DateInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['project'].queryset = Project.objects.order_by('name')
        self.fields['assigned_to'].queryset = User.objects.order_by('username')

        project = None
        project_id = self.data.get('project') or self.initial.get('project')
        if not project_id and self.instance.pk:
            project = self.instance.project
        elif project_id:
            try:
                project = Project.objects.get(pk=project_id)
            except Project.DoesNotExist:
                project = None

        if project is not None:
            self.fields['assigned_to'].queryset = project.members.order_by('username')


class TaskStatusForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['status']