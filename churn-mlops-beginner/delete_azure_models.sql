-- Delete Azure models from database
DELETE FROM "LiteLLM_ProxyModelTable" WHERE model_name = 'azure-gpt-4';
DELETE FROM "LiteLLM_ProxyModelTable" WHERE model_name = 'azure-gpt-35-turbo';
