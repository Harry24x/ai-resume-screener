# Container image of the API for AWS Lambda.
FROM public.ecr.aws/lambda/python:3.12
COPY requirements-core.txt requirements-api.txt ./
RUN pip install --no-cache-dir -r requirements-core.txt -r requirements-api.txt
COPY screener ${LAMBDA_TASK_ROOT}/screener
COPY api.py lambda_handler.py ${LAMBDA_TASK_ROOT}/
CMD ["lambda_handler.handler"]
