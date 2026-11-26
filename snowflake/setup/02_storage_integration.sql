-- ==============================================================================
-- 02. Storage Integration
-- ==============================================================================
-- A Storage Integration securely delegates AWS IAM permissions to Snowflake 
-- without hardcoding AWS access keys or secrets in Snowflake.

-- Use the ACCOUNTADMIN role to create integrations
-- USE ROLE ACCOUNTADMIN;

-- Note: Replace '<YOUR_AWS_ACCOUNT_ID>', '<YOUR_AWS_ROLE_NAME>', and 
-- '<S3_BUCKET_NAME>' with your actual AWS details.

CREATE OR REPLACE STORAGE INTEGRATION s3_api_raw_integration
  TYPE = EXTERNAL_STAGE
  STORAGE_PROVIDER = 'S3'
  ENABLED = TRUE
  STORAGE_AWS_ROLE_ARN = 'arn:aws:iam::<YOUR_AWS_ACCOUNT_ID>:role/<YOUR_AWS_ROLE_NAME>'
  STORAGE_ALLOWED_LOCATIONS = ('s3://<S3_BUCKET_NAME>/raw/');

-- After running the above, run the following command to retrieve the 
-- STORAGE_AWS_IAM_USER_ARN and STORAGE_AWS_EXTERNAL_ID.
-- These values must be added to the Trust Relationship of your AWS IAM role.

-- DESC INTEGRATION s3_api_raw_integration;

-- Grant usage on the integration to the role running the pipeline
-- GRANT USAGE ON INTEGRATION s3_api_raw_integration TO ROLE <YOUR_DATA_ENGINEER_ROLE>;
