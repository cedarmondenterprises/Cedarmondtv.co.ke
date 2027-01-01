from django.db import migrations,models
class Migration(migrations.Migration):
 dependencies=[('news','0018_homepageitem')]
 operations=[migrations.CreateModel(name='ConsentStat',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('date',models.DateField(db_index=True,unique=True)),('accepted',models.PositiveIntegerField(default=0)),('rejected',models.PositiveIntegerField(default=0))],options={'ordering':['-date'],'verbose_name':'cookie consent stat','verbose_name_plural':'cookie consent stats'})]
