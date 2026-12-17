"""Entry point on AWS Lambda."""

from mangum import Mangum

from api import app

handler = Mangum(app, lifespan="off")
