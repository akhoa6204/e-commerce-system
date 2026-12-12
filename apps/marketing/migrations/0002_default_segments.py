from django.db import migrations


def forwards(apps, schema_editor):
    from apps.marketing.segments import seed_segments

    seed_segments(apps.get_model("marketing", "Segment"))


class Migration(migrations.Migration):
    dependencies = [("marketing", "0001_initial")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
