from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('news','0016_backupsettings_drive')]
    operations=[migrations.AddField(model_name='adplacement',name='ends_at',field=models.DateTimeField(blank=True,help_text='Optional expiry. Ad hides automatically after this time.',null=True))]
