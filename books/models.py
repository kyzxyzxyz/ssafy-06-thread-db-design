from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Category(models.Model):
    """F628: 도서 장르 / 사용자 선호 장르"""

    name = models.CharField('장르', max_length=50, unique=True)

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return self.name


class Book(models.Model):
    """F604: 도서"""

    # 필수 필드 4개
    title = models.CharField('도서 제목', max_length=200)
    description = models.TextField('설명')
    customer_review_rank = models.FloatField(
        '회원 리뷰 평점',
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    author = models.CharField('저자', max_length=100)

    # 작성자 (User 1:N Book)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    # F628: 카테고리 (Category 1:N Book)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='books',
        verbose_name='카테고리',
    )

    # F625: AI가 생성한 작가 정보
    author_info = models.TextField(blank=True)
    author_works = models.TextField(blank=True)
    author_image_url = models.URLField(max_length=500, blank=True)

    def __str__(self):
        return self.title


class Thread(models.Model):
    """F605: 도서에 대한 쓰레드(게시글)"""

    # 필수 필드 5개
    title = models.CharField('제목', max_length=200)
    content = models.TextField('내용')
    reading_date = models.DateField('독서일')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Book 1:N Thread
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='threads')
    # 작성자 (User 1:N Thread)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    # 좋아요 (User M:N Thread)
    like_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='like_threads',
        blank=True,
    )

    # F626: AI 생성 커버 이미지
    cover_image = models.ImageField(upload_to='thread_covers/', blank=True)

    def __str__(self):
        return self.title


class Comment(models.Model):
    """F627: 쓰레드 댓글"""

    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.CharField('댓글', max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return self.content
