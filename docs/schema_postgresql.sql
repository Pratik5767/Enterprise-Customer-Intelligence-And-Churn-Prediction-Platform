-- Generated from the SQLAlchemy models (postgresql). Do not edit by hand.

CREATE TABLE customers (
	customer_id VARCHAR(20) NOT NULL, 
	gender VARCHAR(10) NOT NULL, 
	senior_citizen VARCHAR(3) NOT NULL, 
	partner VARCHAR(3) NOT NULL, 
	dependents VARCHAR(3) NOT NULL, 
	tenure INTEGER NOT NULL, 
	phone_service VARCHAR(3) NOT NULL, 
	multiple_lines VARCHAR(30) NOT NULL, 
	internet_service VARCHAR(30) NOT NULL, 
	online_security VARCHAR(30) NOT NULL, 
	online_backup VARCHAR(30) NOT NULL, 
	device_protection VARCHAR(30) NOT NULL, 
	tech_support VARCHAR(30) NOT NULL, 
	streaming_tv VARCHAR(30) NOT NULL, 
	streaming_movies VARCHAR(30) NOT NULL, 
	contract_type VARCHAR(30) NOT NULL, 
	paperless_billing VARCHAR(3) NOT NULL, 
	payment_method VARCHAR(40) NOT NULL, 
	monthly_charges FLOAT NOT NULL, 
	total_charges FLOAT NOT NULL, 
	subscription_start DATE NOT NULL, 
	subscription_status VARCHAR(10) NOT NULL, 
	is_outlier BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (customer_id), 
	CONSTRAINT ck_customers_tenure_nonneg CHECK (tenure >= 0), 
	CONSTRAINT ck_customers_monthly_positive CHECK (monthly_charges > 0)
);

CREATE INDEX ix_customers_contract_type ON customers (contract_type);

CREATE INDEX ix_customers_subscription_status ON customers (subscription_status);

CREATE TABLE model_experiments (
	experiment_id SERIAL NOT NULL, 
	model_name VARCHAR(80) NOT NULL, 
	model_version VARCHAR(20) NOT NULL, 
	dataset_version VARCHAR(40) NOT NULL, 
	metrics JSON NOT NULL, 
	is_selected BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (experiment_id)
);

CREATE INDEX ix_model_experiments_model_name ON model_experiments (model_name);

CREATE TABLE retention_campaigns (
	campaign_id SERIAL NOT NULL, 
	campaign_name VARCHAR(120) NOT NULL, 
	campaign_type VARCHAR(30) NOT NULL, 
	target_segment VARCHAR(200) NOT NULL, 
	selection_rule JSON NOT NULL, 
	owner VARCHAR(80) NOT NULL, 
	status VARCHAR(15) NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE, 
	outcome_window_days INTEGER NOT NULL, 
	holdout_share FLOAT NOT NULL, 
	randomization_seed INTEGER, 
	cost_per_contact FLOAT NOT NULL, 
	incentive_cost FLOAT NOT NULL, 
	fixed_cost FLOAT NOT NULL, 
	value_horizon_months INTEGER NOT NULL, 
	is_synthetic BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (campaign_id), 
	CONSTRAINT ck_campaign_holdout_range CHECK (holdout_share >= 0 AND holdout_share < 1), 
	CONSTRAINT ck_campaign_costs_nonneg CHECK (cost_per_contact >= 0 AND incentive_cost >= 0 AND fixed_cost >= 0), 
	UNIQUE (campaign_name)
);

CREATE INDEX ix_retention_campaigns_owner ON retention_campaigns (owner);

CREATE INDEX ix_retention_campaigns_status ON retention_campaigns (status);

CREATE TABLE billing_records (
	billing_id SERIAL NOT NULL, 
	customer_id VARCHAR(20) NOT NULL, 
	billing_period DATE NOT NULL, 
	amount FLOAT NOT NULL, 
	payment_status VARCHAR(10) NOT NULL, 
	is_synthetic BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (billing_id), 
	CONSTRAINT uq_billing_customer_period UNIQUE (customer_id, billing_period), 
	CONSTRAINT ck_billing_amount_nonneg CHECK (amount >= 0), 
	CONSTRAINT ck_billing_status CHECK (payment_status IN ('paid', 'late', 'failed')), 
	FOREIGN KEY(customer_id) REFERENCES customers (customer_id)
);

CREATE INDEX ix_billing_records_customer_id ON billing_records (customer_id);

CREATE TABLE churn_predictions (
	prediction_id SERIAL NOT NULL, 
	customer_id VARCHAR(20), 
	batch_id VARCHAR(40) NOT NULL, 
	source VARCHAR(10) NOT NULL, 
	model_version VARCHAR(20) NOT NULL, 
	probability FLOAT NOT NULL, 
	threshold FLOAT NOT NULL, 
	flagged_for_review BOOLEAN NOT NULL, 
	risk_level VARCHAR(30) NOT NULL, 
	value_tier VARCHAR(30) NOT NULL, 
	priority_segment VARCHAR(60) NOT NULL, 
	priority_rank INTEGER NOT NULL, 
	top_risk_factors JSON, 
	top_protective_factors JSON, 
	prediction_date TIMESTAMP WITH TIME ZONE NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (prediction_id), 
	CONSTRAINT ck_pred_probability_range CHECK (probability >= 0 AND probability <= 1), 
	FOREIGN KEY(customer_id) REFERENCES customers (customer_id)
);

CREATE INDEX ix_churn_predictions_batch_id ON churn_predictions (batch_id);

CREATE INDEX ix_churn_predictions_model_version ON churn_predictions (model_version);

CREATE INDEX ix_churn_predictions_prediction_date ON churn_predictions (prediction_date);

CREATE INDEX ix_churn_predictions_risk_level ON churn_predictions (risk_level);

CREATE INDEX ix_pred_customer_date ON churn_predictions (customer_id, prediction_date);

CREATE TABLE customer_usage (
	usage_id SERIAL NOT NULL, 
	customer_id VARCHAR(20) NOT NULL, 
	usage_period DATE NOT NULL, 
	usage_metrics JSON NOT NULL, 
	is_synthetic BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (usage_id), 
	CONSTRAINT uq_usage_customer_period UNIQUE (customer_id, usage_period), 
	FOREIGN KEY(customer_id) REFERENCES customers (customer_id)
);

CREATE INDEX ix_customer_usage_customer_id ON customer_usage (customer_id);

CREATE TABLE support_interactions (
	interaction_id SERIAL NOT NULL, 
	customer_id VARCHAR(20) NOT NULL, 
	interaction_type VARCHAR(30) NOT NULL, 
	interaction_date DATE NOT NULL, 
	is_synthetic BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (interaction_id), 
	CONSTRAINT ck_support_type CHECK (interaction_type IN ('billing_query', 'technical_issue', 'plan_change', 'complaint', 'general_enquiry')), 
	FOREIGN KEY(customer_id) REFERENCES customers (customer_id)
);

CREATE INDEX ix_support_customer_date ON support_interactions (customer_id, interaction_date);

CREATE INDEX ix_support_interactions_customer_id ON support_interactions (customer_id);

CREATE TABLE campaign_activities (
	activity_id SERIAL NOT NULL, 
	campaign_id INTEGER NOT NULL, 
	customer_id VARCHAR(20) NOT NULL, 
	assignment VARCHAR(10) NOT NULL, 
	assigned_to VARCHAR(80), 
	status VARCHAR(15) NOT NULL, 
	follow_up_date DATE, 
	contact_attempts INTEGER NOT NULL, 
	last_contact_at TIMESTAMP WITH TIME ZONE, 
	outcome VARCHAR(25), 
	retention_outcome VARCHAR(10), 
	retention_outcome_date DATE, 
	notes VARCHAR(500), 
	prediction_id INTEGER, 
	probability_at_enrollment FLOAT NOT NULL, 
	risk_level_at_enrollment VARCHAR(30) NOT NULL, 
	priority_segment_at_enrollment VARCHAR(60) NOT NULL, 
	priority_rank_at_enrollment INTEGER NOT NULL, 
	monthly_charges_at_enrollment FLOAT NOT NULL, 
	tenure_at_enrollment INTEGER NOT NULL, 
	contract_type_at_enrollment VARCHAR(30) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (activity_id), 
	CONSTRAINT uq_activity_campaign_customer UNIQUE (campaign_id, customer_id), 
	CONSTRAINT ck_activity_attempts_nonneg CHECK (contact_attempts >= 0), 
	FOREIGN KEY(campaign_id) REFERENCES retention_campaigns (campaign_id), 
	FOREIGN KEY(customer_id) REFERENCES customers (customer_id), 
	FOREIGN KEY(prediction_id) REFERENCES churn_predictions (prediction_id)
);

CREATE INDEX ix_activity_rep_status ON campaign_activities (assigned_to, status);

CREATE INDEX ix_campaign_activities_campaign_id ON campaign_activities (campaign_id);

CREATE INDEX ix_campaign_activities_customer_id ON campaign_activities (customer_id);
