import uuid

import pytest
from django.contrib.auth import get_user_model

from audit.models import Action, Trace, TraceModifiee

pytestmark = [pytest.mark.django_db]


# INT-AU01 : RM5, une trace enregistrée ne se réécrit pas
def test_trace_non_modifiable():
    utilisateur = get_user_model().objects.create_user('sara@exemple.tn', 'Lentille-derme-42')
    trace = Trace.objects.create(
        utilisateur=utilisateur, action=Action.EXPORT, analyse=uuid.uuid4()
    )

    trace.action = Action.LECTURE
    with pytest.raises(TraceModifiee):
        trace.save()
