from rest_framework.permissions import BasePermission


class IsModerator(BasePermission):
    """Проверяет, состоит ли пользователь в группе модераторов."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.groups.filter(name="Модераторы").exists()
        )


class IsOwner(BasePermission):
    """Разрешает работу с объектом его владельцу."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        return obj.owner_id == request.user.id


class IsNotModerator(BasePermission):
    """Запрещает доступ модераторам, но не мешает проверке владельца объекта."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and not request.user.groups.filter(name="Модераторы").exists()
        )

    def has_object_permission(self, request, view, obj):
        return True


class IsModeratorOrOwner(BasePermission):
    """Разрешает просмотр и изменение модератору или владельцу."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        is_moderator = request.user.groups.filter(name="Модераторы").exists()
        return is_moderator or obj.owner_id == request.user.id
