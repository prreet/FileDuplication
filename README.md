# Cloud Based Improved File Handling and Duplication Removal Using MD5

Student cloud-computing mini project with:

- React frontend
- FastAPI backend
- email/password sign up and sign in
- JWT-based user sessions
- Amazon S3 for file storage
- DynamoDB for users and file metadata
- MD5-based duplicate detection

The app now supports private user accounts, so each signed-in user can only see and manage their own files.

## Features

- Sign up and sign in with email and password
- Passwords stored securely as hashes
- User-specific file access
- Upload file and compute MD5 hash
- Detect duplicates before storing again
- Store unique files in S3
- Save metadata in DynamoDB
- List, search, filter, download, and delete files
- Dashboard stats per signed-in user
- Serverless-friendly backend for AWS Lambda
- Low-cost AWS setup using S3, DynamoDB, Lambda, and API Gateway

## How the app works

### Authentication

1. A user signs up with email and password.
2. The backend hashes the password and stores the user in the `users` table.
3. On sign in, the backend verifies the password and returns a JWT access token.
4. The frontend stores the token and sends it in the `Authorization: Bearer <token>` header.
5. Protected APIs only work for authenticated users.

### File handling and duplicate detection

1. A signed-in user uploads a file.
2. The backend reads the file bytes and computes the MD5 hash.
3. The backend checks DynamoDB for an existing file record with the same hash.
4. If the file is unique:
   - upload the file to S3
   - save a `unique` metadata record
5. If the file is a duplicate:
   - do not upload the file again
   - save a `duplicate` metadata record for the current user
   - reuse the existing S3 object key

This saves storage while still keeping a record of each user’s upload attempt.

## Folder structure

```text
.
├── backend
│   ├── app
│   │   ├── api
│   │   ├── models
│   │   └── services
│   ├── tests
│   ├── .env.example
│   └── requirements.txt
├── frontend
│   ├── src
│   │   └── components
│   ├── .env.example
│   └── package.json
├── template.yaml
└── README.md
```

## Backend API

### Auth endpoints

- `POST /api/auth/signup`
- `POST /api/auth/signin`
- `GET /api/auth/me`

### File endpoints

- `POST /api/upload`
- `GET /api/files`
- `GET /api/files/{id}`
- `DELETE /api/files/{id}`
- `GET /api/stats`
- `GET /api/download/{id}`
- `GET /health`

All file endpoints require a bearer token.

## DynamoDB design

### 1. File metadata table

Table name example: `ccsmini-file-metadata`

- Primary key: `file_id` as `String`
- GSI 1: `md5_hash-index`
  - partition key: `md5_hash`
  - sort key: `upload_time`
- GSI 2: `owner_user_id-upload_time-index`
  - partition key: `owner_user_id`
  - sort key: `upload_time`

Stored fields include:

- `file_id`
- `owner_user_id`
- `owner_email`
- `original_filename`
- `file_size`
- `mime_type`
- `md5_hash`
- `s3_key`
- `upload_time`
- `upload_status`
- `duplicate_of`

### 2. Users table

Table name example: `ccsmini-users`

- Primary key: `email` as `String`

Stored fields include:

- `email`
- `user_id`
- `password_hash`
- `created_at`

## Environment variables

### Backend

Copy `backend/.env.example` to `backend/.env`.

Important values:

- `STORAGE_BACKEND`: `local` or `aws`
- `AWS_REGION`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_SESSION_TOKEN`: only for temporary/lab credentials
- `S3_BUCKET_NAME`
- `DYNAMODB_TABLE_NAME`
- `DYNAMODB_MD5_INDEX_NAME`
- `FILE_OWNER_INDEX_NAME`
- `USERS_TABLE_NAME`
- `JWT_SECRET_KEY`
- `ACCESS_TOKEN_EXPIRE_MINUTES`

### Frontend

Copy `frontend/.env.example` to `frontend/.env`.

- `VITE_API_BASE_URL`
- `VITE_MAX_FILE_SIZE_MB`

## Run locally

### 1. Start the backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

### 2. Start the frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`.

## Step-by-step AWS setup

This guide avoids AWS CLI. It uses AWS Console plus local zip packaging.

## Part 1: Create the AWS resources

### Step 1: Create the S3 file bucket

1. Open AWS Console.
2. Go to `S3`.
3. Click `Create bucket`.
4. Enter a unique bucket name.
5. Keep the region the same as the rest of your project.
6. Keep `Block all public access` enabled for this file bucket.
7. Create the bucket.

This bucket stores uploaded files only. It should stay private.

### Step 2: Create the DynamoDB file metadata table

1. Open `DynamoDB`.
2. Click `Create table`.
3. Table name: `ccsmini-file-metadata`
4. Partition key: `file_id` with type `String`
5. Billing mode: `On-demand`
6. Create the table.

After the table is created:

1. Open the table.
2. Go to `Indexes`.
3. Create GSI `md5_hash-index`
   - partition key: `md5_hash`
   - sort key: `upload_time`
4. Create GSI `owner_user_id-upload_time-index`
   - partition key: `owner_user_id`
   - sort key: `upload_time`

### Step 3: Create the DynamoDB users table

1. In `DynamoDB`, click `Create table`.
2. Table name: `ccsmini-users`
3. Partition key: `email` with type `String`
4. Billing mode: `On-demand`
5. Create the table.

### Step 4: Create the frontend hosting bucket

1. Open `S3`.
2. Click `Create bucket`.
3. Enter another unique bucket name for the frontend.
4. Create the bucket.

After creation:

1. Open the bucket.
2. Go to `Properties`.
3. Enable `Static website hosting`.
4. Set:
   - Index document: `index.html`
   - Error document: `index.html`
5. Save.

Then:

1. Go to `Permissions`.
2. Turn off `Block all public access` for this frontend bucket only.
3. Add this bucket policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "PublicReadGetObject",
      "Effect": "Allow",
      "Principal": "*",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR_FRONTEND_BUCKET_NAME/*"
    }
  ]
}
```

Replace `YOUR_FRONTEND_BUCKET_NAME`.

## Part 2: Create AWS credentials for the backend

### Step 5: Create an IAM user

1. Open `IAM`.
2. Go to `Users`.
3. Click `Create user`.
4. Give it a name like `ccsmini-backend-user`.
5. Create the user.

### Step 6: Create an access key

1. Open that user.
2. Go to `Security credentials`.
3. Click `Create access key`.
4. Choose the standard programmatic access option.
5. Save:
   - `Access key ID`
   - `Secret access key`

Do not lose the secret key.

### Step 7: Attach permissions

Attach a custom policy with only the required access.

Use this policy and replace bucket/table names:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject"
      ],
      "Resource": "arn:aws:s3:::YOUR_FILE_BUCKET_NAME/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:DeleteItem",
        "dynamodb:Query",
        "dynamodb:Scan"
      ],
      "Resource": [
        "arn:aws:dynamodb:YOUR_REGION:YOUR_ACCOUNT_ID:table/ccsmini-file-metadata",
        "arn:aws:dynamodb:YOUR_REGION:YOUR_ACCOUNT_ID:table/ccsmini-file-metadata/index/*",
        "arn:aws:dynamodb:YOUR_REGION:YOUR_ACCOUNT_ID:table/ccsmini-users"
      ]
    }
  ]
}
```

## Part 3: Run locally with AWS services

### Step 8: Configure `backend/.env`

```env
STORAGE_BACKEND=aws
AWS_REGION=ap-south-1
AWS_ACCESS_KEY_ID=your_access_key_id
AWS_SECRET_ACCESS_KEY=your_secret_access_key
AWS_SESSION_TOKEN=
S3_BUCKET_NAME=your-file-bucket
DYNAMODB_TABLE_NAME=ccsmini-file-metadata
DYNAMODB_MD5_INDEX_NAME=md5_hash-index
FILE_OWNER_INDEX_NAME=owner_user_id-upload_time-index
USERS_TABLE_NAME=ccsmini-users
JWT_SECRET_KEY=replace-this-with-a-long-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=480
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
MAX_FILE_SIZE_MB=10
```

### Step 9: Test locally

1. Run the backend.
2. Run the frontend.
3. Sign up with a new email and password.
4. Upload one file.
5. Upload the same file again.
6. Check:
   - one object should exist in S3
   - two metadata rows may exist in DynamoDB if the second upload is duplicate
   - only your signed-in account sees your files

## Part 4: Deploy backend to AWS without AWS CLI

### Step 10: Build the Lambda zip locally

From the project root:

```bash
cd backend
rm -rf lambda_package backend-deploy.zip
mkdir lambda_package
.venv/bin/python -m pip install -r requirements.txt -t lambda_package
cp -R app lambda_package/app
cd lambda_package
zip -r ../backend-deploy.zip .
cd ..
```

This creates `backend/backend-deploy.zip`.

### Step 11: Create the Lambda function

1. Open `Lambda`.
2. Click `Create function`.
3. Choose `Author from scratch`.
4. Function name: `ccsmini-backend`
5. Runtime: `Python 3.12`
6. Create the function.

### Step 12: Upload the backend zip

1. Open the Lambda function.
2. In the code section, choose `Upload from` -> `.zip file`.
3. Upload `backend-deploy.zip`.
4. Set handler to:

```text
app.main.handler
```

### Step 13: Add Lambda environment variables

In the Lambda function settings, add:

- `APP_NAME`
- `API_PREFIX=/api`
- `STORAGE_BACKEND=aws`
- `AWS_REGION`
- `S3_BUCKET_NAME`
- `DYNAMODB_TABLE_NAME`
- `DYNAMODB_MD5_INDEX_NAME=md5_hash-index`
- `FILE_OWNER_INDEX_NAME=owner_user_id-upload_time-index`
- `USERS_TABLE_NAME=ccsmini-users`
- `MAX_FILE_SIZE_MB=10`
- `CORS_ORIGINS=*`
- `PRESIGNED_URL_EXPIRY_SECONDS=3600`
- `JWT_SECRET_KEY`
- `ACCESS_TOKEN_EXPIRE_MINUTES=480`

Do not put access keys in Lambda if you can avoid it. The Lambda function should use an IAM execution role instead.

### Step 14: Give Lambda permissions

Edit the Lambda execution role and attach a policy allowing:

- S3 `GetObject`, `PutObject`, `DeleteObject` on the file bucket
- DynamoDB `GetItem`, `PutItem`, `DeleteItem`, `Query`, `Scan` on both tables and the file table indexes

### Step 15: Create the HTTP API

1. Open `API Gateway`.
2. Create a new `HTTP API`.
3. Add integration -> your Lambda function.
4. Add route:
   - `ANY /{proxy+}`
5. Deploy the API.
6. Copy the invoke URL.

Your backend base URL will look like:

```text
https://your-api-id.execute-api.your-region.amazonaws.com
```

Your frontend should use:

```text
https://your-api-id.execute-api.your-region.amazonaws.com/api
```

## Part 5: Deploy frontend to S3

### Step 16: Configure production frontend API URL

Create `frontend/.env`:

```env
VITE_API_BASE_URL=https://your-api-id.execute-api.your-region.amazonaws.com/api
VITE_MAX_FILE_SIZE_MB=10
```

### Step 17: Build the frontend

```bash
cd frontend
npm install
npm run build
```

### Step 18: Upload the frontend build to the S3 website bucket

1. Open the frontend bucket in S3.
2. Upload the contents of `frontend/dist/`
3. Make sure `index.html` and the `assets/` folder are uploaded.

### Step 19: Open the website URL

In the frontend bucket `Properties` tab, open the `Static website hosting` URL.

You should now be able to:

- sign up
- sign in
- upload files
- detect duplicates
- view only your own files

## Free-tier and low-cost notes

- Use `Lambda` only when needed, not EC2
- Use `API Gateway HTTP API`, not REST API
- Use `DynamoDB On-demand` for very small student traffic
- Use `S3` static website hosting for the frontend
- Keep file size limits small
- Avoid large test uploads

## Testing

Run backend tests with:

```bash
cd backend
.venv/bin/python -m pytest
```

Run frontend production build with:

```bash
cd frontend
npm run build
```

## Verified status

Verified in this repo:

- backend tests passed: `5 passed`
- frontend production build passed

## Optional: SAM template

The repo also includes [template.yaml](/Users/preet/Documents/CCSmini/template.yaml) for a serverless deployment path using AWS SAM. You can ignore it if you prefer the AWS Console method above.
