from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
from pytube import YouTube
from django.conf import settings
import os
import assemblyai as aai      # Fixed typo
import openai

def home(request):
    return render(request, 'index.html')

def yt_title(link):
    yt = YouTube(link)
    return yt.title

def download_audio(link):
    yt = YouTube(link)
    audio_stream = yt.streams.filter(only_audio=True).first()
    os.makedirs(settings.MEDIA_ROOT, exist_ok=True)  # Ensures media dir exists!
    audio_file = audio_stream.download(
        output_path=str(settings.MEDIA_ROOT),
        filename='audio.mp3'
    )
    base, ext = os.path.splitext(audio_file)
    new_file = base + '.mp3'
    os.rename(audio_file, new_file)
    return new_file

def get_transcript(link):
    audio_file = download_audio(link)
    aai.settings.api_key = 'YOUR_ASSEMBLYAI_API_KEY'   # << Replace with real key
    transcriber = aai.Transcriber()
    transcript = transcriber.transcribe(audio_file, language_code='en')
    return transcript.text

def generate_blog_content(title, transcript):
    openai.api_key = 'YOUR_OPENAI_API_KEY'             # << Replace with real key
    prompt = f"Generate a detailed blog post based on the following title and transcript:\n\nTitle: {title}\n\nTranscript: {transcript}\n\nBlog Post:"
    response = openai.Completion.create(
        engine="text-davinci-003",
        prompt=prompt,
        max_tokens=1500,
    )
    return response.choices[0].text.strip()

@csrf_exempt
def generate_blog(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            yt_link = data['link']
        except (KeyError, json.JSONDecodeError):
            return JsonResponse({'error': 'Invalid data'}, status=400)
        title = yt_title(yt_link)
        transcript = get_transcript(yt_link)
        if not transcript:
            return JsonResponse({'error': 'Could not retrieve transcript'}, status=500)
        blog_content = generate_blog_content(title, transcript)
        if not blog_content:
            return JsonResponse({'error': 'Could not generate blog content'}, status=500)
        return JsonResponse({'title': title, 'content': blog_content})
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=400)

def login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            return redirect('/')
        else:
            error = "Invalid username or password"
            return render(request, 'login.html', {'error': error})
    return render(request, 'login.html')

def signup(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        if password != confirm_password:
            error = "Passwords do not match"
            return render(request, 'signup.html', {'error': error})
        if User.objects.filter(username=username).exists():
            error = "Username already taken"
            return render(request, 'signup.html', {'error': error})
        if User.objects.filter(email=email).exists():
            error = "Email already registered"
            return render(request, 'signup.html', {'error': error})
        user = User.objects.create_user(username=username, email=email, password=password)
        user.save()
        auth_login(request, user)
        return redirect('/')
    return render(request, 'signup.html')

def logout(request):
    auth_logout(request)
    return redirect('/')
