import uuid

from django.db import models


class RaceDemoWallet(models.Model):
    """A throwaway balance used only by the race_demo command.

    It has no link to users or to any real financial table. Each demo run
    creates one row tagged with a fresh ``run_id`` and deletes it afterwards.
    The balance is an integer (like paisa) to avoid floating-point surprises.
    """

    run_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    balance = models.BigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "race demo wallet"

    def __str__(self):
        return f"RaceDemoWallet {self.run_id} (balance {self.balance})"
