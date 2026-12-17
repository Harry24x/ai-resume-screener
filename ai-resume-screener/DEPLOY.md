# Deploying the API to AWS Lambda

**This has not been deployed or built yet. Deploying can cost money.**

## Before you start
1. Check what your AWS account's free plan covers today (Lambda, ECR image storage,
   CloudWatch logs) and when it ends.
2. Create a budget alert in AWS Billing. It warns you, it does not stop charges.
3. Install the AWS CLI, the AWS SAM CLI and Docker.

## Deploy
```bash
sam build
sam deploy --guided --resolve-image-repos
```
Enter your Groq key and a long random API key when asked. Do not save them in `samconfig.toml`.

## Test
```bash
curl <Url>health
curl -H "X-API-Key: <your key>" -F "cv=@cv.pdf" -F "job=<job.txt" <Url>check
```

## Remove everything
```bash
sam delete
```
Then check in ECR that no image repository is left.

## Known limits
- Anyone who knows the address can call it and cause invocations, even though they get
  a 401 without the key.
- The keys are Lambda environment variables. For a real service use a secrets manager.
