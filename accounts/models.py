from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """F602: AbstractUser를 상속받는 커스텀 User 모델.

    아이디(username), 비밀번호, 이메일, 성, 이름은 AbstractUser가 제공한다.
    """

    GENDER_CHOICES = [
        ('M', '남성'),
        ('F', '여성'),
    ]

    gender = models.CharField('성별', max_length=1, choices=GENDER_CHOICES, blank=True)
    age = models.PositiveIntegerField('나이', null=True, blank=True)
    weekly_avg_reading_time = models.PositiveIntegerField('주간 평균 독서 시간(시간)', null=True, blank=True)
    annual_reading_amount = models.PositiveIntegerField('연간 독서량(권)', null=True, blank=True)
    profile_image = models.ImageField('프로필 사진', upload_to='profile_images/', blank=True)

    # 팔로우 기능: User <-> User M:N (비대칭)
    followings = models.ManyToManyField(
        'self',
        symmetrical=False,
        related_name='followers',
        blank=True,
    )

    # F628: 선호 장르 (Category <-> User M:N)
    interested_categories = models.ManyToManyField(
        'books.Category',
        related_name='interested_users',
        blank=True,
        verbose_name='관심 장르',
    )

    def __str__(self):
        return self.username
