![ERD](docs/djangoerd.png)

# Blog API

Django REST API for user authentication, posts, categories, tags and comments.
The project uses JWT authentication, Redis caching and Celery background tasks.

## Requirements

- Python 3.12+
- Redis 7+
- Dependencies from `requirements/base.txt`

Install Python dependencies:

```bash
pip install -r requirements/dev.txt
```

Copy `settings/.env.example` to `settings/.env` and set a local secret key:

```dotenv
BLOG_ENV_ID=local
BLOG_SECRET_KEY=replace-this-with-a-long-random-secret
BLOG_REDIS_URL=redis://localhost:6379/0
```

## Database Setup

Apply database migrations:

```bash
python manage.py migrate
```

## Database Seeding

Create sample data:

```bash
python manage.py seed
```

The seed command creates sample users, posts, comments, categories and tags.
The shared password for seeded users is `SEED_PASSWORD` from
`apps/blog/management/commands/seed.py` (currently `qwerty1234!`).

To clear seeded data before creating it again:

```bash
python manage.py seed --clear
```

## Run Redis

Start Redis with Docker:

```bash
docker run -d --name blog-redis -p 6379:6379 redis:7
```

Check that Redis is available:

```bash
docker exec -it blog-redis redis-cli ping
```

Expected response:

```text
PONG
```

Redis is used both as the Django cache and as the Celery task broker.

## Run the API

```bash
python manage.py runserver
```

## API

All API URLs have no trailing slash.

### Authentication

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/auths/v1/users/register` | Public |
| POST | `/api/auths/v1/users/login` | Public |
| POST | `/api/auths/v1/token/refresh` | Public |
| GET | `/api/auths/v1/users/me` | Authenticated |
| PATCH | `/api/auths/v1/users/me` | Authenticated |

Register request:

```json
{
  "email": "emily@example.com",
  "first_name": "Emily",
  "last_name": "Johnson",
  "password": "Use-a-strong-password"
}
```

Login request:

```json
{
  "email": "emily@example.com",
  "password": "Use-a-strong-password"
}
```

The login response body contains the user's profile. The tokens are returned
in response headers:

- `X-Access-Token`
- `X-Refresh-Token`

Send the access token on protected requests:

```http
Authorization: Bearer <access-token>
```

Access tokens live for 15 minutes. Refresh tokens live for 1 day.

Refresh request:

```json
{
  "refresh": "<refresh-token>"
}
```

The refreshed access token is returned in `X-Access-Token`.

### Blog

| Method | Endpoint | Access |
|---|---|---|
| GET | `/api/blog/v1/categories` | Public |
| GET | `/api/blog/v1/tags` | Public |
| GET | `/api/blog/v1/posts` | Public |
| POST | `/api/blog/v1/posts` | Authenticated |
| GET | `/api/blog/v1/posts/<id>` | Public; author's own drafts |
| PATCH | `/api/blog/v1/posts/<id>` | Post author |
| DELETE | `/api/blog/v1/posts/<id>` | Post author or staff |
| GET | `/api/blog/v1/posts/<id>/comments` | Public for published posts |
| POST | `/api/blog/v1/posts/<id>/comments` | Authenticated; published posts |

The posts list contains published posts, newest first, 10 per page.
Use `?page=2` for another page and `?category=django` to filter by category slug.

Create a post:

```json
{
  "title": "My first API post",
  "body": "Text of the post.",
  "category": 2,
  "tags": [1, 5],
  "status": "draft"
}
```

Create a comment:

```json
{
  "body": "Great post!"
}
```

### Postman

Import `docs/blog-api.postman_collection.json` into Postman.
Set the collection variables:

- `base_url` — normally `http://127.0.0.1:8000`
- `access_token` — value from `X-Access-Token`
- `refresh_token` — value from `X-Refresh-Token`
- `post_id` — ID of a post to test

The login and refresh requests automatically save token response headers
to collection variables when the Postman test scripts run.

## Celery Email Task

Emails are printed to the worker terminal; no real email service is configured.

Start a worker in a second terminal (Windows):

```bash
celery -A settings worker --loglevel=info --pool=solo
```

On other operating systems:

```bash
celery -A settings worker --loglevel=info
```

When a user comments on a published post, the API saves the comment and queues
`send_new_comment_email` in Redis. The API responds without waiting for the
email task. A comment made by the post author does not trigger an email.

## Admin Panel

Create an administrator:

```bash
python manage.py createsuperuser
```

Run the development server:

```bash
python manage.py runserver
```

Open the admin panel at http://127.0.0.1:8000/admin/.

## Complete Local Startup

With Redis running and `settings/.env` configured:

```bash
python manage.py migrate
python manage.py seed
python manage.py runserver
```

In a second terminal:

```bash
celery -A settings worker --loglevel=info --pool=solo
```

## Admin Screenshots

Screenshots are available in `docs/screenshots/`.
