from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('news','0014_article_what_to_know')]
    operations=[migrations.CreateModel(name='BackupSettings',fields=[('id',models.PositiveSmallIntegerField(default=1,editable=False,primary_key=True,serialize=False)),('enabled',models.BooleanField(default=True)),('recipient_email',models.EmailField(default='cedarmondenterprises@gmail.com',max_length=254)),('interval_hours',models.PositiveSmallIntegerField(default=24)),('last_backup_at',models.DateTimeField(blank=True,null=True)),('last_status',models.CharField(blank=True,max_length=500))],options={'verbose_name':'Backup settings','verbose_name_plural':'Backup settings'})]
