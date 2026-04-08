from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def ensure_default_groups(sender, **kwargs):
    if sender.name != 'core':
        return

    manager_group, _ = Group.objects.get_or_create(name='manager')
    member_group, _ = Group.objects.get_or_create(name='team_member')

    model_names = ['project', 'task', 'team', 'membership']
    manager_permissions = Permission.objects.filter(
        codename__in=[f'{action}_{model}' for model in model_names for action in ['add', 'change', 'delete', 'view']]
    )
    member_permissions = Permission.objects.filter(
        codename__in=[f'view_{model}' for model in model_names] + ['change_task']
    )

    manager_group.permissions.set(manager_permissions)
    member_group.permissions.set(member_permissions)