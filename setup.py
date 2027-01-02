from setuptools import setup

with open("README.md") as f:
    long_description = f.read()

memcache_cache_reqs = [
    'pymemcache>=3.5.2'
]

redis_reqs = [
    "redis>=3.5.3",
]

extra_reqs = {
    'memcache': [
        'pymemcache>=3.5.2'
    ],
    'test': [
        'autopep8>=2.3.2',
        'flake8>=7.3.0',
        'flake8-use-fstring>=1.4',
        'isort>=7.0.0'
    ],
    'redis': redis_reqs,
}

setup(
    name='spotipy',
    version='3.0.0.dev0',
    description='A light weight Python library for the Spotify Web API',
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="@plamere",
    author_email="paul@echonest.com",
    url='https://spotipy.readthedocs.org/',
    project_urls={
        'Source': 'https://github.com/spotipy-dev/spotipy',
    },
    python_requires='>=3.8',
    install_requires=[
        "requests>=2.25.0",
        "urllib3>=1.26.0"
    ],
    extras_require=extra_reqs,
    license='MIT',
    packages=['spotipy'])
