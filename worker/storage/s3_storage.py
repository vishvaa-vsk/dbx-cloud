import boto3
from botocore.exceptions import ClientError
from worker.storage.base import BaseStorage


class S3Storage(BaseStorage):
    """AWS S3 storage backend."""

    def __init__(
        self,
        bucket: str,
        region: str = "us-east-1",
        access_key: str = "",
        secret_key: str = "",
    ):
        self.bucket = bucket
        self.s3 = boto3.client(
            "s3",
            region_name=region,
            aws_access_key_id=access_key if access_key else None,
            aws_secret_access_key=secret_key if secret_key else None,
        )

    def upload(self, local_path: str, remote_key: str) -> str:
        """Upload file to S3."""
        self.s3.upload_file(
            local_path,
            self.bucket,
            remote_key,
            ExtraArgs={"ServerSideEncryption": "AES256"},
        )
        return remote_key

    def download(self, remote_key: str, local_path: str) -> str:
        """Download file from S3."""
        self.s3.download_file(self.bucket, remote_key, local_path)
        return local_path

    def exists(self, remote_key: str) -> bool:
        """Check if file exists in S3."""
        try:
            self.s3.head_object(Bucket=self.bucket, Key=remote_key)
            return True
        except ClientError:
            return False

    def get_url(self, remote_key: str) -> str:
        """Get presigned URL for S3 object."""
        return self.s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": remote_key},
            ExpiresIn=3600,
        )
