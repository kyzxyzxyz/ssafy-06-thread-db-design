import datetime
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Book, Category, Comment, Thread

User = get_user_model()


@override_settings(OPENAI_API_KEY='')
@mock.patch('books.ai.search_wikipedia', return_value={'extract': '위키 요약', 'image_url': ''})
class BooksFlowTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user('alice', password='pw-Strong-123')
        self.bob = User.objects.create_user('bob', password='pw-Strong-123')
        self.category = Category.objects.get(name='소설/시/희곡')
        self.book = Book.objects.create(
            title='데미안', description='성장 소설', customer_review_rank=9,
            author='헤르만 헤세', user=self.alice, category=self.category,
        )
        self.thread = Thread.objects.create(
            title='내면의 거울', content='감상', reading_date=datetime.date(2025, 10, 8),
            book=self.book, user=self.alice,
        )

    def test_categories_seeded(self, _):
        self.assertEqual(Category.objects.count(), 7)

    def test_index_and_filter(self, _):
        other = Category.objects.get(name='과학')
        Book.objects.create(title='코스모스', description='d', customer_review_rank=8,
                            author='칼 세이건', user=self.bob, category=other)
        res = self.client.get(reverse('books:index'))
        self.assertContains(res, '데미안')
        self.assertContains(res, '코스모스')
        res = self.client.get(reverse('books:index') + f'?category={other.pk}')
        self.assertNotContains(res, '데미안')
        self.assertContains(res, '코스모스')

    def test_create_requires_login(self, _):
        res = self.client.get(reverse('books:create'))
        self.assertRedirects(res, reverse('accounts:login') + '?next=' + reverse('books:create'))

    def test_create_book_sets_user_and_author_info(self, _):
        self.client.login(username='bob', password='pw-Strong-123')
        res = self.client.post(reverse('books:create'), {
            'title': '어린왕자', 'description': '동화', 'customer_review_rank': 10,
            'author': '생텍쥐페리', 'category': self.category.pk,
        })
        book = Book.objects.get(title='어린왕자')
        self.assertRedirects(res, reverse('books:detail', args=[book.pk]))
        self.assertEqual(book.user, self.bob)
        self.assertEqual(book.author_info, '위키 요약')

    def test_create_invalid_shows_errors(self, _):
        self.client.login(username='bob', password='pw-Strong-123')
        res = self.client.post(reverse('books:create'), {'title': '', 'customer_review_rank': 99})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Book.objects.count(), 1)
        self.assertTrue(res.context['form'].errors)

    def test_only_owner_sees_and_uses_update_delete(self, _):
        self.client.login(username='bob', password='pw-Strong-123')
        res = self.client.get(reverse('books:detail', args=[self.book.pk]))
        self.assertNotContains(res, 'UPDATE')
        self.assertEqual(self.client.get(reverse('books:update', args=[self.book.pk])).status_code, 403)
        self.client.post(reverse('books:delete', args=[self.book.pk]))
        self.assertTrue(Book.objects.filter(pk=self.book.pk).exists())

        self.client.login(username='alice', password='pw-Strong-123')
        res = self.client.get(reverse('books:detail', args=[self.book.pk]))
        self.assertContains(res, 'UPDATE')
        res = self.client.post(reverse('books:delete', args=[self.book.pk]))
        self.assertRedirects(res, reverse('books:index'))
        self.assertFalse(Book.objects.exists())

    def test_delete_rejects_get(self, _):
        self.client.login(username='alice', password='pw-Strong-123')
        res = self.client.get(reverse('books:delete', args=[self.book.pk]))
        self.assertEqual(res.status_code, 405)

    def test_thread_crud(self, _):
        self.client.login(username='bob', password='pw-Strong-123')
        res = self.client.post(reverse('books:thread_create', args=[self.book.pk]), {
            'title': '새 쓰레드', 'content': '내용', 'reading_date': '2025-11-01',
        })
        thread = Thread.objects.get(title='새 쓰레드')
        self.assertRedirects(res, reverse('books:thread_detail', args=[self.book.pk, thread.pk]))
        self.assertEqual(thread.user, self.bob)

        url = reverse('books:thread_update', args=[self.book.pk, thread.pk])
        self.assertContains(self.client.get(url), '새 쓰레드')
        self.client.post(url, {'title': '수정됨', 'content': '내용', 'reading_date': '2025-11-02'})
        thread.refresh_from_db()
        self.assertEqual(thread.title, '수정됨')

        # 다른 사람의 쓰레드는 수정/삭제 불가
        other_url = reverse('books:thread_update', args=[self.book.pk, self.thread.pk])
        self.assertEqual(self.client.get(other_url).status_code, 403)
        self.client.post(reverse('books:thread_delete', args=[self.book.pk, self.thread.pk]))
        self.assertTrue(Thread.objects.filter(pk=self.thread.pk).exists())

        res = self.client.post(reverse('books:thread_delete', args=[self.book.pk, thread.pk]))
        self.assertRedirects(res, reverse('books:detail', args=[self.book.pk]))
        self.assertFalse(Thread.objects.filter(pk=thread.pk).exists())

    def test_like_toggle(self, _):
        url = reverse('books:like', args=[self.book.pk, self.thread.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.login(username='bob', password='pw-Strong-123')
        self.client.post(url)
        self.assertTrue(self.thread.like_users.filter(pk=self.bob.pk).exists())
        res = self.client.post(url)
        self.assertRedirects(res, reverse('books:thread_detail', args=[self.book.pk, self.thread.pk]))
        self.assertFalse(self.thread.like_users.filter(pk=self.bob.pk).exists())

    def test_comments(self, _):
        create_url = reverse('books:comment_create', args=[self.book.pk, self.thread.pk])
        self.client.post(create_url, {'content': '익명'})
        self.assertFalse(Comment.objects.exists())

        self.client.login(username='bob', password='pw-Strong-123')
        self.client.post(create_url, {'content': '공감합니다!'})
        comment = Comment.objects.get()
        self.assertEqual(comment.user, self.bob)
        res = self.client.get(reverse('books:thread_detail', args=[self.book.pk, self.thread.pk]))
        self.assertContains(res, '공감합니다!')
        self.assertContains(res, reverse('accounts:profile', args=['bob']))

        delete_url = reverse('books:comment_delete', args=[self.book.pk, self.thread.pk, comment.pk])
        self.client.login(username='alice', password='pw-Strong-123')
        self.client.post(delete_url)
        self.assertTrue(Comment.objects.exists())
        self.client.login(username='bob', password='pw-Strong-123')
        self.client.post(delete_url)
        self.assertFalse(Comment.objects.exists())


class AccountsFlowTests(TestCase):
    def test_signup_logs_in_with_categories(self):
        cats = list(Category.objects.values_list('pk', flat=True)[:2])
        res = self.client.post(reverse('accounts:signup'), {
            'username': 'newbie', 'password1': 'pw-Strong-123', 'password2': 'pw-Strong-123',
            'email': 'n@example.com', 'gender': 'F', 'age': 20,
            'weekly_avg_reading_time': 5, 'annual_reading_amount': 30,
            'interested_categories': cats,
        })
        self.assertRedirects(res, reverse('books:index'))
        user = User.objects.get(username='newbie')
        self.assertEqual(user.interested_categories.count(), 2)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_login_logout(self):
        User.objects.create_user('alice', password='pw-Strong-123')
        res = self.client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'wrong'})
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.context['form'].errors)
        res = self.client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'pw-Strong-123'})
        self.assertRedirects(res, reverse('books:index'))
        self.assertContains(self.client.get(reverse('books:index')), 'My Profile')
        self.assertEqual(self.client.get(reverse('accounts:logout')).status_code, 405)
        self.client.post(reverse('accounts:logout'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_ignores_external_next(self):
        User.objects.create_user('alice', password='pw-Strong-123')
        res = self.client.post(reverse('accounts:login') + '?next=https://evil.example.com/',
                               {'username': 'alice', 'password': 'pw-Strong-123'})
        self.assertRedirects(res, reverse('books:index'))

    def test_profile_follow(self):
        alice = User.objects.create_user('alice', password='pw-Strong-123')
        bob = User.objects.create_user('bob', password='pw-Strong-123')
        url = reverse('accounts:profile', args=['bob'])
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.login(username='alice', password='pw-Strong-123')
        self.assertContains(self.client.get(url), '팔로우')
        follow_url = reverse('accounts:follow', args=[bob.pk])
        res = self.client.post(follow_url)
        self.assertRedirects(res, url)
        self.assertIn(alice, bob.followers.all())
        self.assertContains(self.client.get(url), '언팔로우')
        self.client.post(follow_url)
        self.assertNotIn(alice, bob.followers.all())
        # 자기 자신은 팔로우 불가
        self.client.post(reverse('accounts:follow', args=[alice.pk]))
        self.assertFalse(alice.followers.exists())
        self.assertContains(self.client.get(reverse('accounts:profile', args=['alice'])), '회원탈퇴')

    def test_update_hides_admin_fields(self):
        User.objects.create_user('alice', password='pw-Strong-123')
        self.client.login(username='alice', password='pw-Strong-123')
        res = self.client.get(reverse('accounts:update'))
        self.assertNotContains(res, 'is_superuser')
        self.assertNotContains(res, 'is_staff')
        res = self.client.post(reverse('accounts:update'), {'username': 'alice', 'age': 33, 'is_staff': 'on'})
        self.assertRedirects(res, reverse('books:index'))
        user = User.objects.get(username='alice')
        self.assertEqual(user.age, 33)
        self.assertFalse(user.is_staff)

    def test_change_password_keeps_session(self):
        User.objects.create_user('alice', password='pw-Strong-123')
        self.client.login(username='alice', password='pw-Strong-123')
        res = self.client.post(reverse('accounts:change_password'), {
            'old_password': 'pw-Strong-123',
            'new_password1': 'new-Strong-456', 'new_password2': 'new-Strong-456',
        })
        self.assertRedirects(res, reverse('books:index'))
        self.assertIn('_auth_user_id', self.client.session)

    def test_delete_account(self):
        User.objects.create_user('alice', password='pw-Strong-123')
        self.client.login(username='alice', password='pw-Strong-123')
        self.assertEqual(self.client.get(reverse('accounts:delete')).status_code, 405)
        self.client.post(reverse('accounts:delete'))
        self.assertFalse(User.objects.filter(username='alice').exists())
