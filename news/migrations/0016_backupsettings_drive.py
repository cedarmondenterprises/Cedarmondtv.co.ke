from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('news','0015_backupsettings')]
    operations=[migrations.AddField(model_name='backupsettings',name='drive_enabled',field=models.BooleanField(default=False,help_text='Also upload backup to Google Drive. Requires GOOGLE_DRIVE_* secrets in server .env.')),migrations.AddField(model_name='backupsettings',name='drive_folder_id',field=models.CharField(blank=True,help_text='Google Drive folder ID shared with the backup account.',max_length=120))]
