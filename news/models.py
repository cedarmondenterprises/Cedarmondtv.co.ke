import math
import re
import uuid
from django.conf import settings
from django.utils.html import strip_tags
from django_prose_editor.fields import ProseEditorField
from simple_history.models import HistoricalRecords
from .editor import EXTENSIONS, sanitize_html
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone
from django.core.validators import FileExtensionValidator, MinValueValidator, MaxValueValidator, RegexValidator
from django.core.exceptions import ValidationError

def image_size(value):
    if value.size > 8 * 1024 * 1024:
        raise ValidationError('Images must be 8 MB or smaller.')

class Category(models.Model):
    name = models.CharField(max_length=60)
    slug = models.SlugField(unique=True)
    position = models.PositiveIntegerField(default=0)
    class Meta: ordering = ['position','name']
    def __str__(self): return self.name
    def get_absolute_url(self): return reverse('category',args=[self.slug])

class Tag(models.Model):
    name = models.CharField(max_length=60)
    slug = models.SlugField(unique=True)
    def __str__(self): return self.name
    def get_absolute_url(self): return reverse('tag',args=[self.slug])

class Author(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    bio = models.TextField(blank=True)
    def __str__(self): return self.name
    def get_absolute_url(self): return reverse('author',args=[self.slug])

class ArticleQuerySet(models.QuerySet):
    def live(self):
        return self.filter(status='published',published_at__lte=timezone.now()).select_related('category','author','media_asset')

class Article(models.Model):
    title = models.CharField(max_length=220)
    slug = models.SlugField(unique=True,max_length=240)
    summary = models.TextField(max_length=400)
    what_to_know = models.TextField(blank=True,help_text='Optional: three editor-approved bullets, one per line. Leave empty to hide.')
    body = ProseEditorField(extensions=EXTENSIONS,sanitize=True)
    history = HistoricalRecords()
    owner = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name='articles')
    thumbnail = models.ImageField(upload_to='thumbnails/%Y/%m/',blank=True,editable=False)
    media_asset = models.ForeignKey('MediaAsset',on_delete=models.SET_NULL,null=True,blank=True,related_name='articles')
    deadline = models.DateTimeField(null=True,blank=True,db_index=True)
    assignment_notes = models.TextField(blank=True,max_length=3000,help_text='Private instructions for the reporter; never shown publicly.')
    category = models.ForeignKey(Category,on_delete=models.PROTECT)
    author = models.ForeignKey(Author,on_delete=models.PROTECT)
    tags = models.ManyToManyField(Tag,blank=True)
    image = models.ImageField(upload_to='articles/%Y/%m/',blank=True,validators=[image_size,FileExtensionValidator(['jpg','jpeg','png','webp'])])
    image_alt = models.CharField(max_length=200,blank=True,help_text='Describe what is visible in the photo. Required when an image is attached.')
    image_credit = models.CharField(max_length=200,blank=True)
    status = models.CharField(max_length=12,choices=[('draft','Draft'),('review','In review'),('published','Published')],default='draft')
    published_at = models.DateTimeField(default=timezone.now,db_index=True,help_text='Future dates become visible automatically when reached.')
    updated_at = models.DateTimeField(auto_now=True)
    homepage_rank = models.PositiveSmallIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(99)], help_text='Higher numbers appear earlier among homepage stories. Leave at 0 to use the normal publication order.')
    featured = models.BooleanField(default=False)
    breaking = models.BooleanField(default=False)
    editors_pick = models.BooleanField(default=False)
    seo_title = models.CharField(max_length=70,blank=True)
    seo_description = models.CharField(max_length=160,blank=True)
    objects = ArticleQuerySet.as_manager()
    class Meta:
        ordering = ['-published_at']
        indexes = [models.Index(fields=['status','published_at'])]
        permissions = [('publish_article','Can publish articles')]
    def __str__(self): return self.title
    def get_absolute_url(self): return reverse('article',args=[self.slug])
    @property
    def display_title(self):
        # House style: sentence case, KSh currency (KSh650m, KSh9.66bn).
        title = re.sub(r'^Analysis:\s*','',self.title,flags=re.I)
        title = re.sub(r'\b(?:KSh|Sh)\s?([\d,.]+)\s*(?:Billion|billion|bn)\b', r'KSh\1bn', title)
        title = re.sub(r'\b(?:KSh|Sh)\s?([\d,.]+)\s*(?:Million|million|m)\b', r'KSh\1m', title)
        title = re.sub(r'\bSh\s?([\d,.]+)', r'KSh\1', title)
        # Stored titles may be Title Case. Lowercase only known common
        # words; any other capitalised word is treated as a proper noun
        # (Kevin Kariuki, Acwa, Europe, Smartmatic) and keeps its capital.
        common = set('''a about above across act action active address admits after again against age agency ahead aid aim air all alliance allow allows alone along already also although always among an analysis announce announces annual another answer anti accept accepts cheers stops short endorsement backing remains gives pressure appeal appeals appear appears apply appoints approach area army around arrest arrested arrive arrives as ask asks assault at attack attacks attempt attend august author authority available avoid await awaits back backing ban bankers banks banquet base battle be beaten become becomes before begins behind below benefit beside best bet better between bid big bill billion board body boost border both branch break bring brings budget build building business busy but buy by call calls campaign cancel cap capital care carry case cash catch cause centre challenge chance change charges check chief children choice church city civil claim claims clash class clear clears close closes club coach coalition coast code come comes commission committee common community company compare competition complete concern conditions conference confirm confirms congress consent consider construction contact continue contract control controls cope core cost costs council count country county court cover crisis criticise criticism cross culture current customer cut daily damage data date day days dead deal death debate debt decide decides decision declare declares decline decrease deep defend deficit delay deliver delivers demand demands demo deny department deputy describe design despite detail develop development device die dies direct director discover discuss dispute district doctor document dollar door double down draft draw drive drop drought drug dry due during each early earn east easy economy education effect effort eight election elite elites emergency employ empty end ends energy enforce engine enjoy enough enter entire entry environment equipment era escape establish estate ethnic europe-wide even event every evidence exam example exchange executive exercise expect expert expansion residue explain explains export exports expose express extend extra face fact factory fail fair faith fall falls family famous farm farming fast fatal fate father fault fear fears feature federal fee fees fellow festival fever few fight figure file fill film final finance find finds fine fire firm first fiscal fish five flag flat flood floor flow fly focus folk follow follows food foot for force foreign forest forget form former forward found founder four free freedom freeze fresh friend from front fuel full fund funding funeral future gain game gap garden gas gather general get gets gift girl give gives glad glass global go goes gold good government governor governors grab grade grant great green grid ground group grow grows growth guard guest guide guilty gun half hall hand happen happy hard harm harvest have head health hear heart heat heavy help helps her here hero hidden high highway hill hire history hit hold holds holiday home honey hope hospital host hotel hour hours house how however huge human hunt hurt icon idea identify image impact implement import imports improve in include includes income increase industry infant inflation infrastructure injury inquiry inside insist install instead insurance intend interest internal international internet interview introduce invest investor invite involve issue issues it item jail january job jobs join joins judge jump june jury just keep keeps key kick kill killed killer kills kind king know known labour lack lady land language large last late launch law lawsuit lead leader leaders leads league learn leave leaves left legal lend lesson let letter level levy liability licence life lift light like limit line link list live lives living loan local lock long look looks lose loses loss lost lot love low lower machine main major make makes manage manager many march margin mark market marriage married mass master match matter may mayor meal mean measure media medicine meet meets member members memory men mention message metal meter method middle might mile milk mine minimum minister ministry minor minute miss mission mobile mode model modern money month months more morning most mother motion motor mount move moves movie much murder museum music must name nation national native near nearly need needs negotiate neighbour network never new news next night nine no noble nod none nor normal north not note notice now number nurse object obtain occupation occur ocean odd off offer offers officer official officials often oil old olympic on once one online only open opens operate opinion opponent opposition option or order ordinary organ other others our out outcome outside over own owner pace pack page pain paint pair palace panel paper parade parent park part participant party pass passes past pastor path patient pattern pay payment payments peace peak people per percent performance period permanent permit person phase phone photo pick picks picture piece pilot pioneer place plan plans plant platform play player please pledge plot police policy political poll polls poor popular population port pose position positive possess post posts pound poverty power practice praise pray predict predicts prepare prepares present president press pressure pretty prevent price prices pride priest prime principal print prison private prize probe problem procedure proceed proceeds process produce product profession professor profit programme project promise promises promote proof property propose protect protest protests proud prove provide public publish pull purchase push put qualify quality quarter queen question questions quick quiet quit race raid rail rain raise raises rally rate rates reach reaches react read ready real reason receive receives recent record records recover red reduce refer reform refuse regard region regional register registration regular reject relate release relief rely remain remains remember remind remote remove rent repair repeat replace report reports represent request require rescue research resident resign resist resolve resource respond response rest restaurant restore restrict result results retail retain retire return returns reveal revenue review rice rich ride right rights ring rise rises risk rival road rob rock role roll roof room root rope rough round route row rub rule rules run runs rural rush sad safe sail sale sales same sample sanction save saves say says scale scandal school science score search season seat second secret section sector secure security see seed seek seeks seem seize select sell sells send sends senior sense sentence separate series serious serve service services session set sets settle seven several severe shake share shares sharp sheet shelf shell shift shine ship shock shoot shooting shop short shot should shoulder show shows shut sick side sign signs silent silver similar simple since sing single sister sit site situation six size skill skin sleep slice slide slight slim slip slow small smart smile smoke smooth snake snow so soccer social society soft soil solar soldier solid solution solve some son song soon sophisticated sorry sort sought soul sound soup source south space spare speak speaks special species speech speed spend spending sphere spill spin spirit split spokesman sponsor sport sports spot spread spring square stability stable stadium staff stage stair stake stand stands star stars start starts state statement station stay stays steady steal steel steep stem step steps stick still stir stock stop stops store storm story straight strain strategy stream street strength stress stretch strict strike strikes string strip strong structure student studio study stuff style subject submit subsidy succeed success such sudden suffer sugar suggest suit summer summit super supply support supports supreme sure surface surgery surprise surround survey survive suspect suspects sustain swear sweep sweet swim swing symbol system table tackle take takes tale talent talk talks tank tap target task taste tax taxi tea teach team tear technical technology teen tell tells temperature temple temporary ten tend term terms terror test tests text than thank that the their them theme then theory therapy there these they thick thief thin thing think third this those though thought thousand threat three through throw ticket tide tie tight till time tiny tip tire title to today together toll tomato tomorrow tone tongue tonight too tool top topic total touch tough tour toward tower town toxic toy trace track trade traffic trail train transfer transform transit transport travel treat treaty tree trend trial tribe trick trigger trip troop trouble truck true trust try tube turn turns twice two type typical ugly ultimate unable uncover under union unique unit united university unknown unless until up update upgrade upon upper urban urge us use used user users usual utility vacation valley valuable value van various vary vast vehicle vendor venture venue verdict version very vessel veteran via victim victory video view village violate violence violent virtual virus visible visit visitor voice vote voter voters votes voting vow vows wage wait waits wake walk wall want wants war ward warn warns warning wash waste watch water wave way weak wealth weapon wear weather wedding week weekly weigh welcome welfare well west wet what wheel when where while whip whisper white who whole whom why wide wife wild will win wind window wine wing winner wins winter wipe wire wisdom wise wish with withdraw witness woman women wonder wood word work worker workers works world worry worth would wound wrap write writes wrong yard year years yellow yesterday yet yield you young your youth zone'''.split())
        raw_words = title.split()
        rest = [w.strip('.,:;!?()\'"') for w in raw_words[1:]]
        rest = [w for w in rest if w[:1].isalpha()]
        title_cased = bool(rest) and sum(w[:1].isupper() for w in rest) / len(rest) > 0.6
        words=[]
        for i,word in enumerate(raw_words):
            core=word.strip('.,:;!?()\'"')
            base=core.lower().replace('\u2019s','').replace("'s",'')
            parts=base.split('-')
            if not title_cased or i==0 or core.isupper() or any(ch.isdigit() for ch in core):
                words.append(word)
            elif all(part in common for part in parts):
                words.append(word.lower())
            else:
                words.append(word)
        result = ' '.join(words).replace("'",'\u2019')
        return result[:1].upper() + result[1:]
    @property
    def show_card_date(self):
        return bool(self.published_at and timezone.localtime(self.published_at).date() != timezone.localdate())
    @property
    def body_halves(self):
        import re
        parts=re.split(r'(</p>)',self.rendered_body)
        paras=[''.join(parts[i:i+2]) for i in range(0,len(parts)-1,2)]
        mid=max(1,len(paras)//2)
        return ''.join(paras[:mid]),''.join(paras[mid:])
    @property
    def what_to_know_bullets(self):
        return [line.strip(' -•') for line in self.what_to_know.splitlines() if line.strip()][:3]
    @property
    def was_updated(self):
        return bool(self.updated_at and self.published_at and (self.updated_at-self.published_at).total_seconds()>3600)
    @property
    def reading_minutes(self): return max(1,math.ceil(len(strip_tags(self.body).split())/220))
    @property
    def rendered_body(self):
        body=sanitize_html(self.body)
        body=re.sub(r'\b(?:KSh|Sh)\s?([\d,.]+)\s*(?:billion|Billion)\b',r'KSh\1bn',body)
        body=re.sub(r'\b(?:KSh|Sh)\s?([\d,.]+)\s*(?:million|Million)\b',r'KSh\1m',body)
        return re.sub(r'\bSh\s?([\d,.]+)',r'KSh\1',body)
    @property
    def display_image(self): return self.image or (self.media_asset.image if self.media_asset_id else None)
    @property
    def display_thumbnail(self): return self.thumbnail if self.image else (self.media_asset.thumbnail if self.media_asset_id else None)
    @property
    def display_alt(self):
        alt = self.image_alt if self.image else (self.media_asset.alt_text if self.media_asset_id else '')
        return alt if alt and alt.strip(' .') else self.title
    @property
    def display_credit(self):
        credit=self.image_credit if self.image else (self.media_asset.credit if self.media_asset_id else '')
        return credit or 'Illustrative image'
    @transaction.atomic
    def save(self,*args,**kwargs):
        # Serialize URL changes and reserve every current/past slug permanently.
        previous = type(self).objects.select_for_update().filter(pk=self.pk).values_list('slug',flat=True).first() if self.pk else None
        self.body = sanitize_html(self.body)
        from .media import optimize_article_image
        optimize_article_image(self)
        super().save(*args,**kwargs)
        for slug in {self.slug, previous} - {None, ''}:
            reservation, _ = ArticleURL.objects.get_or_create(slug=slug,defaults={'article':self})
            if reservation.article_id != self.pk:
                raise ValidationError({'slug':'This address belongs to another story, including its URL history.'})
    def clean(self):
        if ArticleURL.objects.filter(slug=self.slug).exclude(article_id=self.pk).exists():
            raise ValidationError({'slug':'This address is reserved by another story.'})
        if self.image and not self.image_alt:
            raise ValidationError({'image_alt':'Describe the image for readers using assistive technology.'})


class LiveBlog(models.Model):
    STATUS_DRAFT = 'draft'
    STATUS_LIVE = 'live'
    STATUS_CLOSED = 'closed'
    STATUS_CHOICES = [(STATUS_DRAFT,'Draft'),(STATUS_LIVE,'Live'),(STATUS_CLOSED,'Closed')]

    title = models.CharField(max_length=220)
    slug = models.SlugField(max_length=240,unique=True)
    summary = models.TextField(max_length=400)
    category = models.ForeignKey(Category,on_delete=models.PROTECT,related_name='live_blogs')
    author = models.ForeignKey(Author,on_delete=models.PROTECT,related_name='live_blogs')
    cover_asset = models.ForeignKey('MediaAsset',on_delete=models.SET_NULL,null=True,blank=True,related_name='live_blogs')
    status = models.CharField(max_length=10,choices=STATUS_CHOICES,default=STATUS_DRAFT,db_index=True)
    published_at = models.DateTimeField(null=True,blank=True,db_index=True)
    started_at = models.DateTimeField(null=True,blank=True)
    closed_at = models.DateTimeField(null=True,blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-published_at','-pk']
        indexes = [models.Index(fields=['status','published_at'], name='news_liveblog_status_pub_idx')]
        verbose_name = 'live coverage'
        verbose_name_plural = 'live coverage'

    def __str__(self): return self.title
    def get_absolute_url(self): return reverse('live_blog',args=[self.slug])
    @property
    def display_image(self): return self.cover_asset.image if self.cover_asset_id else None
    @property
    def display_alt(self): return self.cover_asset.alt_text if self.cover_asset_id else ''
    @property
    def is_open(self): return self.status == self.STATUS_LIVE

    def clean(self):
        super().clean()
        if self.closed_at and self.started_at and self.closed_at < self.started_at:
            raise ValidationError({'closed_at':'The close time cannot be earlier than the start time.'})

    def save(self,*args,**kwargs):
        if self.status in {self.STATUS_LIVE,self.STATUS_CLOSED} and not self.published_at:
            self.published_at=timezone.now()
        if self.status == self.STATUS_LIVE:
            if not self.started_at: self.started_at=timezone.now()
            self.closed_at=None
        elif self.status == self.STATUS_CLOSED and not self.closed_at:
            self.closed_at=timezone.now()
        super().save(*args,**kwargs)


class LiveBlogUpdate(models.Model):
    live_blog = models.ForeignKey(LiveBlog,on_delete=models.CASCADE,related_name='updates')
    content = ProseEditorField(extensions=EXTENSIONS,sanitize=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name='live_blog_updates')
    published = models.BooleanField(default=False)
    pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True,db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-pinned','-created_at','-pk']
        indexes = [models.Index(fields=['live_blog','published','created_at'], name='news_liveupd_blog_pub_time_idx')]
        verbose_name = 'live coverage update'
        verbose_name_plural = 'live coverage updates'

    def __str__(self): return f'{self.live_blog}: {self.created_at:%Y-%m-%d %H:%M}'

    @property
    def rendered_content(self): return sanitize_html(self.content)

    def save(self,*args,**kwargs):
        self.content=sanitize_html(self.content)
        super().save(*args,**kwargs)


class Subscription(models.Model):
    email = models.EmailField(unique=True)
    active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True,blank=True)
    token_version = models.UUIDField(default=uuid.uuid4,editable=False)
    def __str__(self): return self.email

class ReaderMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=150)
    message = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)
    def __str__(self): return self.subject

class AdPlacement(models.Model):
    label = models.CharField(max_length=100)
    position = models.CharField(max_length=20,choices=[('header','Header'),('sidebar','Sidebar')],unique=True)
    image = models.ImageField(upload_to='ads/',validators=[image_size,FileExtensionValidator(['jpg','jpeg','png','webp'])])
    destination = models.URLField()
    active = models.BooleanField(default=True)
    ends_at = models.DateTimeField(null=True,blank=True,help_text='Optional expiry. Ad hides automatically after this time.')
    def __str__(self): return self.label


class AdSenseConfiguration(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    active = models.BooleanField(default=False, help_text='Leave off until the site is approved by AdSense and the privacy notice and required consent choices are in place.')
    publisher_id = models.CharField(max_length=23, blank=True, validators=[RegexValidator(r'^ca-pub-\d{16}$', 'Enter a Google publisher ID in the form ca-pub-1234567890123456.')], help_text='Publisher ID only. Never paste script or HTML here.')
    header_slot_id = models.CharField(max_length=20, blank=True, validators=[RegexValidator(r'^\d{6,20}$', 'Enter the numeric ad unit ID from AdSense.')])
    article_slot_id = models.CharField(max_length=20, blank=True, validators=[RegexValidator(r'^\d{6,20}$', 'Enter the numeric ad unit ID from AdSense.')])
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'AdSense configuration'
        verbose_name_plural = 'AdSense configuration'

    def __str__(self): return 'Google AdSense settings'

    def clean(self):
        super().clean()
        if self.pk != 1:
            raise ValidationError('Only the single site-wide AdSense configuration is allowed.')
        if self.active and (not self.publisher_id or not (self.header_slot_id or self.article_slot_id)):
            raise ValidationError('To enable AdSense, provide a publisher ID and at least one ad unit ID.')

    def save(self,*args,**kwargs):
        self.pk = 1
        super().save(*args,**kwargs)


class BreakingNewsTicker(models.Model):
    message = models.CharField(max_length=240, help_text='Short, verified text shown in the scrolling breaking-news strip.')
    link = models.URLField(blank=True, help_text='Optional destination, such as the full article URL.')
    active = models.BooleanField(default=True, help_text='Turn off to hide this message without deleting it.')
    starts_at = models.DateTimeField(default=timezone.now, help_text='The message becomes visible at this time (Nairobi time in the admin).')
    ends_at = models.DateTimeField(help_text='The message stops appearing at this time (Nairobi time in the admin).')
    scroll_seconds = models.PositiveSmallIntegerField(default=32, validators=[MinValueValidator(10), MaxValueValidator(90)], help_text='Seconds for one pass across the screen. Choose 10–90 seconds.')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-starts_at', '-pk']
        indexes = [models.Index(fields=['active', 'starts_at', 'ends_at'])]
        verbose_name = 'breaking-news ticker message'
        verbose_name_plural = 'breaking-news ticker messages'

    def __str__(self): return self.message

    def clean(self):
        super().clean()
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({'ends_at': 'End time must be later than start time.'})


class ArticleDailyView(models.Model):
    DEVICE_TYPES = [('mobile','Mobile'),('tablet','Tablet'),('desktop','Desktop'),('other','Other')]
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='daily_views')
    viewed_on = models.DateField(db_index=True)
    country_code = models.CharField(max_length=2, default='ZZ', help_text='ISO country code from the trusted edge, or ZZ when unavailable.')
    device_type = models.CharField(max_length=10, choices=DEVICE_TYPES, default='other')
    view_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-viewed_on','-view_count']
        constraints = [models.UniqueConstraint(fields=['article','viewed_on','country_code','device_type'], name='unique_daily_article_view_dimension')]
        indexes = [models.Index(fields=['viewed_on','country_code']), models.Index(fields=['viewed_on','device_type'])]
        verbose_name = 'article analytics'
        verbose_name_plural = 'article analytics'

    def __str__(self): return f'{self.article} · {self.viewed_on} · {self.view_count} views'


class Page(models.Model):
    title = models.CharField(max_length=180)
    slug = models.SlugField(unique=True)
    body = ProseEditorField(extensions=EXTENSIONS,sanitize=True)
    seo_title = models.CharField(max_length=70,blank=True)
    seo_description = models.CharField(max_length=160,blank=True)
    published = models.BooleanField(default=False)
    position = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    history = HistoricalRecords()
    class Meta: ordering = ['position','title']
    def __str__(self): return self.title
    def get_absolute_url(self): return reverse('page',args=[self.slug])
    @property
    def rendered_body(self):
        body=sanitize_html(self.body)
        body=re.sub(r'\b(?:KSh|Sh)\s?([\d,.]+)\s*(?:billion|Billion)\b',r'KSh\1bn',body)
        body=re.sub(r'\b(?:KSh|Sh)\s?([\d,.]+)\s*(?:million|Million)\b',r'KSh\1m',body)
        return re.sub(r'\bSh\s?([\d,.]+)',r'KSh\1',body)
    def save(self,*args,**kwargs):
        self.body=sanitize_html(self.body)
        super().save(*args,**kwargs)

class Campaign(models.Model):
    subject = models.CharField(max_length=150)
    body = models.TextField(help_text='Plain-text newsletter. A personal unsubscribe link is appended automatically.')
    queued_at = models.DateTimeField(null=True,blank=True,editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: permissions = [('send_campaign','Can send newsletter campaigns')]
    def __str__(self): return self.subject

class CampaignDelivery(models.Model):
    campaign = models.ForeignKey(Campaign,on_delete=models.CASCADE)
    subscriber = models.ForeignKey(Subscription,on_delete=models.CASCADE)
    email = models.ForeignKey('post_office.Email',on_delete=models.SET_NULL,null=True,blank=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['campaign','subscriber'],name='one_campaign_per_subscriber')]


class ArticleURL(models.Model):
    slug = models.SlugField(unique=True,max_length=240)
    article = models.ForeignKey(Article,on_delete=models.CASCADE,related_name='url_history')
    def __str__(self): return self.slug

class MediaAsset(models.Model):
    title = models.CharField(max_length=180)
    image = models.ImageField(upload_to='library/%Y/%m/',validators=[image_size,FileExtensionValidator(['jpg','jpeg','png','webp'])])
    thumbnail = models.ImageField(upload_to='library/thumbnails/%Y/%m/',blank=True,editable=False)
    alt_text = models.CharField(max_length=200)
    credit = models.CharField(max_length=200)
    rights = models.CharField(max_length=300,help_text='Record ownership, licence or permission to publish.')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.title
    def save(self,*args,**kwargs):
        from .media import optimize_article_image
        optimize_article_image(self)
        super().save(*args,**kwargs)

class EditorialComment(models.Model):
    article = models.ForeignKey(Article,on_delete=models.CASCADE,related_name='editorial_comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True)
    message = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True,blank=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name='+')
    class Meta: ordering=['created_at','pk']

class DraftRecovery(models.Model):
    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    article = models.ForeignKey(Article,on_delete=models.CASCADE,null=True,blank=True)
    data = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    base_updated_at = models.CharField(max_length=60,blank=True)
    saved_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering=['-saved_at']

class StoryComment(models.Model):
    PENDING='pending'
    APPROVED='approved'
    REJECTED='rejected'
    STATUS_CHOICES=[(PENDING,'Awaiting moderation'),(APPROVED,'Approved'),(REJECTED,'Rejected')]
    article=models.ForeignKey(Article,on_delete=models.CASCADE,related_name='reader_comments')
    display_name=models.CharField(max_length=80)
    body=models.TextField(max_length=2000)
    status=models.CharField(max_length=10,choices=STATUS_CHOICES,default=PENDING,db_index=True)
    created_at=models.DateTimeField(auto_now_add=True,db_index=True)
    moderated_at=models.DateTimeField(null=True,blank=True)
    moderated_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True)
    class Meta:
        ordering=['-created_at','-pk']
        indexes=[models.Index(fields=['article','status','-created_at'])]
    def __str__(self): return f'{self.display_name} on {self.article}'


class ElectionDeadline(models.Model):
    title=models.CharField(max_length=160)
    date=models.DateField()
    meaning=models.TextField(max_length=400)
    source_label=models.CharField(max_length=80,default='Official source')
    source_url=models.URLField()
    active=models.BooleanField(default=True)
    class Meta: ordering=['date']
    def __str__(self): return f'{self.date} {self.title}'


class BackupSettings(models.Model):
    id=models.PositiveSmallIntegerField(primary_key=True,default=1,editable=False)
    enabled=models.BooleanField(default=True)
    recipient_email=models.EmailField(default='cedarmondenterprises@gmail.com')
    interval_hours=models.PositiveSmallIntegerField(default=24)
    drive_enabled=models.BooleanField(default=False,help_text='Also upload backup to Google Drive. Requires GOOGLE_DRIVE_* secrets in server .env.')
    drive_folder_id=models.CharField(max_length=120,blank=True,help_text='Google Drive folder ID shared with the backup account.')
    last_backup_at=models.DateTimeField(null=True,blank=True)
    last_status=models.CharField(max_length=500,blank=True)
    class Meta: verbose_name='Backup settings'; verbose_name_plural='Backup settings'
    def save(self,*a,**k): self.pk=1; super().save(*a,**k)
    def __str__(self): return 'Automatic backup settings'

class HomepageItem(models.Model):
    KINDS=[('brief','Today in brief'),('election','Election 2027 hub'),('explainer','Explainer'),('factcheck','Fact-check'),('video','Video'),('money','Money box'),('fixture','Sports fixture')]
    kind=models.CharField(max_length=20,choices=KINDS,db_index=True)
    title=models.CharField(max_length=220)
    text=models.TextField(blank=True,max_length=600)
    verdict=models.CharField(max_length=60,blank=True,help_text='Fact-check verdict e.g. True, False, Misleading')
    url=models.URLField(blank=True)
    source_label=models.CharField(max_length=100,blank=True)
    video_url=models.URLField(blank=True,help_text='MP4/WebM or YouTube embed URL; loads only when tapped')
    position=models.PositiveSmallIntegerField(default=0)
    active=models.BooleanField(default=True)
    updated_at=models.DateTimeField(auto_now=True)
    class Meta: ordering=['kind','position','-updated_at']
    def __str__(self): return f'{self.get_kind_display()}: {self.title}'

class ConsentStat(models.Model):
    date=models.DateField(unique=True,db_index=True)
    accepted=models.PositiveIntegerField(default=0)
    rejected=models.PositiveIntegerField(default=0)
    class Meta: ordering=['-date'];verbose_name='cookie consent stat';verbose_name_plural='cookie consent stats'
    def __str__(self): return f'{self.date}: {self.accepted} accepted, {self.rejected} rejected'
