from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies=[('news','0012_adsense_readiness')]
    operations=[migrations.CreateModel(name='ElectionDeadline',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('title',models.CharField(max_length=160)),('date',models.DateField()),('meaning',models.TextField(max_length=400)),('source_label',models.CharField(default='Official source',max_length=80)),('source_url',models.URLField()),('active',models.BooleanField(default=True))],options={'ordering':['date']})]
