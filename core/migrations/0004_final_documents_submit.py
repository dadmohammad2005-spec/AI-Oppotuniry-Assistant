from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0003_opportunity_source_type_opportunity_submitted_by_and_more")]
    operations = [
        migrations.AlterField(
            model_name="documentvault", name="doc_type",
            field=models.CharField(choices=[
                ("cv", "CV / Resume"), ("transcript", "Transcript"),
                ("degree", "Degree"), ("cnic", "CNIC"),
                ("passport", "Passport"), ("photo", "Photo"),
                ("ielts", "IELTS / English Test"),
                ("recommendation", "Recommendation Letter"),
                ("other", "Other")], max_length=20)),
        migrations.AddField(model_name="applicationtracker", name="submitted_at",
                            field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="applicationtracker", name="restricted_consent_at",
                            field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="applicationtracker", name="included_documents",
                            field=models.TextField(blank=True, help_text="Names/types of vault documents included in the submission pack")),
    ]
