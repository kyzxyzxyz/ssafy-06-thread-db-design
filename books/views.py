from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from . import ai
from .forms import BookForm, CommentForm, ThreadForm
from .models import Book, Category, Comment, Thread


# ---------------------------------------------------------------- Book
@require_safe
def index(request):
    """F615: 전체 도서 조회 (+ F628 카테고리 필터)"""
    books = Book.objects.select_related('category').order_by('-pk')
    selected = request.GET.get('category')
    if selected:
        books = books.filter(category_id=selected)
    context = {
        'books': books,
        'categories': Category.objects.all(),
        'selected': selected,
    }
    return render(request, 'books/index.html', context)


@login_required
@require_http_methods(['GET', 'POST'])
def create(request):
    """F616: 도서 생성 (+ F625 작가 정보 생성)"""
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            book = form.save(commit=False)
            book.user = request.user
            for field, value in ai.generate_author_info(book).items():
                setattr(book, field, value)
            book.save()
            return redirect('books:detail', book.pk)
    else:
        form = BookForm()
    return render(request, 'books/create.html', {'form': form})


@require_safe
def detail(request, pk):
    """F617: 단일 도서 조회 + 쓰레드 목록"""
    book = get_object_or_404(Book, pk=pk)
    context = {
        'book': book,
        'threads': book.threads.select_related('user').order_by('-created_at'),
    }
    return render(request, 'books/detail.html', context)


@login_required
@require_http_methods(['GET', 'POST'])
def update(request, pk):
    """F618: 도서 수정 (작성자만)"""
    book = get_object_or_404(Book, pk=pk)
    if book.user != request.user:
        return HttpResponseForbidden('작성자만 수정할 수 있습니다.')

    if request.method == 'POST':
        old_author = book.author
        form = BookForm(request.POST, instance=book)
        if form.is_valid():
            book = form.save(commit=False)
            if book.author != old_author:
                for field, value in ai.generate_author_info(book).items():
                    setattr(book, field, value)
            book.save()
            return redirect('books:detail', book.pk)
    else:
        form = BookForm(instance=book)
    return render(request, 'books/update.html', {'form': form, 'book': book})


@require_POST
def delete(request, pk):
    """F619: 도서 삭제 (작성자만)"""
    book = get_object_or_404(Book, pk=pk)
    if request.user.is_authenticated and book.user == request.user:
        book.delete()
        return redirect('books:index')
    return redirect('books:detail', pk)


# ---------------------------------------------------------------- Thread
@login_required
@require_http_methods(['GET', 'POST'])
def thread_create(request, pk):
    """F620: 쓰레드 생성 (+ F626 커버 이미지 생성)"""
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        form = ThreadForm(request.POST)
        if form.is_valid():
            thread = form.save(commit=False)
            thread.book = book
            thread.user = request.user
            thread.save()
            ai.generate_cover_image(thread)
            return redirect('books:thread_detail', book.pk, thread.pk)
    else:
        form = ThreadForm()
    return render(request, 'books/thread_create.html', {'form': form, 'book': book})


@require_safe
def thread_detail(request, pk, thread_pk):
    """F621: 쓰레드 조회 (+ F627 댓글 목록)"""
    thread = get_object_or_404(Thread, pk=thread_pk, book_id=pk)
    context = {
        'thread': thread,
        'book': thread.book,
        'comments': thread.comments.select_related('user'),
        'comment_form': CommentForm(),
        'is_liked': (
            request.user.is_authenticated
            and thread.like_users.filter(pk=request.user.pk).exists()
        ),
    }
    return render(request, 'books/thread_detail.html', context)


@login_required
@require_http_methods(['GET', 'POST'])
def thread_update(request, pk, thread_pk):
    """F622: 쓰레드 수정 (작성자만)"""
    thread = get_object_or_404(Thread, pk=thread_pk, book_id=pk)
    if thread.user != request.user:
        return HttpResponseForbidden('작성자만 수정할 수 있습니다.')

    if request.method == 'POST':
        form = ThreadForm(request.POST, instance=thread)
        if form.is_valid():
            form.save()
            return redirect('books:thread_detail', pk, thread.pk)
    else:
        form = ThreadForm(instance=thread)
    return render(request, 'books/thread_update.html', {'form': form, 'thread': thread})


@require_POST
def thread_delete(request, pk, thread_pk):
    """F623: 쓰레드 삭제 (작성자만) 후 도서 상세로 이동"""
    thread = get_object_or_404(Thread, pk=thread_pk, book_id=pk)
    if request.user.is_authenticated and thread.user == request.user:
        thread.cover_image.delete(save=False)
        thread.delete()
        return redirect('books:detail', pk)
    return redirect('books:thread_detail', pk, thread_pk)


@require_POST
def like(request, pk, thread_pk):
    """F624: 쓰레드 좋아요 / 좋아요 취소"""
    if not request.user.is_authenticated:
        return redirect('accounts:login')
    thread = get_object_or_404(Thread, pk=thread_pk, book_id=pk)
    if thread.like_users.filter(pk=request.user.pk).exists():
        thread.like_users.remove(request.user)
    else:
        thread.like_users.add(request.user)
    return redirect('books:thread_detail', pk, thread_pk)


# ---------------------------------------------------------------- Comment
@require_POST
def comment_create(request, pk, thread_pk):
    """F627: 댓글 생성"""
    if not request.user.is_authenticated:
        return redirect('accounts:login')
    thread = get_object_or_404(Thread, pk=thread_pk, book_id=pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.thread = thread
        comment.user = request.user
        comment.save()
    return redirect('books:thread_detail', pk, thread_pk)


@require_POST
def comment_delete(request, pk, thread_pk, comment_pk):
    """F627: 댓글 삭제 (작성자만)"""
    comment = get_object_or_404(Comment, pk=comment_pk, thread_id=thread_pk)
    if request.user.is_authenticated and comment.user == request.user:
        comment.delete()
    return redirect('books:thread_detail', pk, thread_pk)
