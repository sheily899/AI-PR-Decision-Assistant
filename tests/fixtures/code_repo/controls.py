def update_account(user, value):
    if has_permission(user, "account:update"):  # noqa: F821 - static analysis fixture
        with transaction.atomic():  # noqa: F821 - static analysis fixture
            user.status = value
    return user


def update_label(item, label):
    item.label = label
    return item
