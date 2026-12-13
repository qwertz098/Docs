-- Schema of Docs 0.1.0, schema version 1 (commit 7835968), postgresql. Made by tests/make_baseline_schema.py.

CREATE TABLE access_group (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	description VARCHAR(300), 
	sync BOOLEAN, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE app_user (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	login VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(300), 
	is_admin BOOLEAN NOT NULL, 
	active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	must_change_password BOOLEAN, 
	email VARCHAR(200), 
	authelia_digest VARCHAR(300), 
	sessions_valid_since TIMESTAMP WITH TIME ZONE, 
	lang VARCHAR(8), 
	PRIMARY KEY (id), 
	UNIQUE (login)
);

CREATE TABLE audit_log (
	id SERIAL NOT NULL, 
	at TIMESTAMP WITH TIME ZONE NOT NULL, 
	actor VARCHAR(160) NOT NULL, 
	action VARCHAR(40) NOT NULL, 
	document_id VARCHAR(36), 
	detail JSON NOT NULL, 
	prev_hash VARCHAR(64) NOT NULL, 
	hash VARCHAR(64) NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE bank_account (
	id VARCHAR(36) NOT NULL, 
	space_id VARCHAR(36), 
	name VARCHAR(120) NOT NULL, 
	iban VARCHAR(34) NOT NULL, 
	bic VARCHAR(11), 
	holder VARCHAR(70), 
	currency VARCHAR(3) NOT NULL, 
	csv_mapping JSON, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_bank_account_iban ON bank_account (iban);

CREATE INDEX ix_bank_account_space_id ON bank_account (space_id);

CREATE TABLE contract_reminder (
	contract_id VARCHAR(36) NOT NULL, 
	what VARCHAR(40) NOT NULL, 
	day DATE NOT NULL, 
	sent_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (contract_id, what, day)
);

CREATE TABLE correspondent (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	match TEXT, 
	matching VARCHAR(10) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE doc_type (
	id VARCHAR(36) NOT NULL, 
	code VARCHAR(40) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	match TEXT, 
	matching VARCHAR(10) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
);

CREATE TABLE login_throttle (
	key VARCHAR(200) NOT NULL, 
	failures INTEGER NOT NULL, 
	last_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	locked_until TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (key)
);

CREATE TABLE mailbox (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(80) NOT NULL, 
	space_id VARCHAR(36), 
	host VARCHAR(200) NOT NULL, 
	port INTEGER NOT NULL, 
	security VARCHAR(10) NOT NULL, 
	username VARCHAR(200), 
	password_enc TEXT, 
	folder VARCHAR(200) NOT NULL, 
	interval_min INTEGER NOT NULL, 
	read_only BOOLEAN NOT NULL, 
	sync_tags BOOLEAN NOT NULL, 
	store_mail BOOLEAN NOT NULL, 
	only_keyword VARCHAR(80), 
	mark_filed BOOLEAN NOT NULL, 
	filed_keyword VARCHAR(80) NOT NULL, 
	enabled BOOLEAN NOT NULL, 
	uid_validity INTEGER, 
	last_uid INTEGER NOT NULL, 
	last_run_at TIMESTAMP WITH TIME ZONE, 
	last_error VARCHAR(300), 
	kind VARCHAR(10), 
	m365 JSON, 
	PRIMARY KEY (id)
);

CREATE TABLE proposal (
	id VARCHAR(36) NOT NULL, 
	command VARCHAR(60) NOT NULL, 
	payload JSON NOT NULL, 
	actor VARCHAR(160) NOT NULL, 
	status VARCHAR(10) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	decided_at TIMESTAMP WITH TIME ZONE, 
	user_id VARCHAR(36), 
	space_id VARCHAR(36), 
	document_id VARCHAR(36), 
	decided_by VARCHAR(120), 
	PRIMARY KEY (id)
);

CREATE TABLE quarantine (
	id VARCHAR(36) NOT NULL, 
	filename VARCHAR(255) NOT NULL, 
	content_type VARCHAR(120) NOT NULL, 
	sha256 VARCHAR(64) NOT NULL, 
	storage_key VARCHAR(300) NOT NULL, 
	findings JSON NOT NULL, 
	status VARCHAR(10) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	size_bytes INTEGER, 
	source VARCHAR(20), 
	actor VARCHAR(160), 
	space_id VARCHAR(36), 
	PRIMARY KEY (id)
);

CREATE TABLE saved_view (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	query JSON NOT NULL, 
	owner_id VARCHAR(36), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	builtin VARCHAR(20), 
	position INTEGER, 
	hidden BOOLEAN, 
	PRIMARY KEY (id)
);

CREATE TABLE setting (
	key VARCHAR(80) NOT NULL, 
	value JSON NOT NULL, 
	active BOOLEAN NOT NULL, 
	PRIMARY KEY (key)
);

CREATE TABLE source (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(80) NOT NULL, 
	space_id VARCHAR(36), 
	kind VARCHAR(10) NOT NULL, 
	path TEXT NOT NULL, 
	username VARCHAR(200), 
	password_enc TEXT, 
	recursive BOOLEAN NOT NULL, 
	subfolder_tags BOOLEAN NOT NULL, 
	tags JSON NOT NULL, 
	after VARCHAR(10) NOT NULL, 
	interval_min INTEGER NOT NULL, 
	enabled BOOLEAN NOT NULL, 
	seen JSON NOT NULL, 
	refused JSON, 
	last_run_at TIMESTAMP WITH TIME ZONE, 
	last_error VARCHAR(300), 
	shared_inbox BOOLEAN, 
	m365 JSON, 
	PRIMARY KEY (id)
);

CREATE TABLE tag (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	kind VARCHAR(10) NOT NULL, 
	color VARCHAR(9) NOT NULL, 
	parent_id VARCHAR(36), 
	"group" VARCHAR(60), 
	match TEXT, 
	matching VARCHAR(10) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_tag_name UNIQUE (name, kind, parent_id), 
	FOREIGN KEY(parent_id) REFERENCES tag (id) ON DELETE SET NULL
);

CREATE TABLE workflow (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	enabled BOOLEAN NOT NULL, 
	position INTEGER NOT NULL, 
	trigger JSON NOT NULL, 
	conditions JSON NOT NULL, 
	actions JSON NOT NULL, 
	space_id VARCHAR(36), 
	created_by VARCHAR(36), 
	PRIMARY KEY (id)
);

CREATE TABLE auth_session (
	id VARCHAR(64) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	kind VARCHAR(10) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES app_user (id) ON DELETE CASCADE
);

CREATE INDEX ix_auth_session_user_id ON auth_session (user_id);

CREATE TABLE bank_txn (
	id VARCHAR(36) NOT NULL, 
	account_id VARCHAR(36) NOT NULL, 
	booking_date DATE NOT NULL, 
	value_date DATE, 
	amount NUMERIC(14, 2) NOT NULL, 
	currency VARCHAR(3) NOT NULL, 
	name VARCHAR(140), 
	iban VARCHAR(34), 
	purpose TEXT, 
	reference VARCHAR(140), 
	statement_doc_id VARCHAR(36), 
	status VARCHAR(10) NOT NULL, 
	fingerprint VARCHAR(64) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_txn_fingerprint UNIQUE (account_id, fingerprint), 
	FOREIGN KEY(account_id) REFERENCES bank_account (id) ON DELETE CASCADE
);

CREATE INDEX ix_bank_txn_account_id ON bank_txn (account_id);

CREATE TABLE contract (
	id VARCHAR(36) NOT NULL, 
	space_id VARCHAR(36), 
	kind VARCHAR(12) NOT NULL, 
	name VARCHAR(160) NOT NULL, 
	provider VARCHAR(160), 
	number VARCHAR(80), 
	iban VARCHAR(34), 
	account_id VARCHAR(36), 
	amount NUMERIC(14, 2), 
	currency VARCHAR(3), 
	interval VARCHAR(10), 
	start DATE, 
	"end" DATE, 
	notice_until DATE, 
	note TEXT, 
	remind_to JSON, 
	PRIMARY KEY (id), 
	FOREIGN KEY(account_id) REFERENCES bank_account (id) ON DELETE SET NULL
);

CREATE INDEX ix_contract_space_id ON contract (space_id);

CREATE TABLE device (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	name VARCHAR(80) NOT NULL, 
	pair_key VARCHAR(64), 
	pair_until TIMESTAMP WITH TIME ZONE, 
	token_hash VARCHAR(64), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	last_used_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES app_user (id) ON DELETE CASCADE, 
	UNIQUE (pair_key), 
	UNIQUE (token_hash)
);

CREATE INDEX ix_device_user_id ON device (user_id);

CREATE TABLE group_member (
	group_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (group_id, user_id), 
	FOREIGN KEY(group_id) REFERENCES access_group (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES app_user (id) ON DELETE CASCADE
);

CREATE INDEX ix_group_member_user_id ON group_member (user_id);

CREATE TABLE notify_channel (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	kind VARCHAR(12) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	config JSON NOT NULL, 
	minimal BOOLEAN NOT NULL, 
	enabled BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES app_user (id) ON DELETE CASCADE
);

CREATE TABLE proxy_seen (
	id VARCHAR(64) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	first_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES app_user (id) ON DELETE CASCADE
);

CREATE INDEX ix_proxy_seen_user_id ON proxy_seen (user_id);

CREATE TABLE space (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	kind VARCHAR(10) NOT NULL, 
	owner_id VARCHAR(36), 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES app_user (id) ON DELETE CASCADE
);

CREATE TABLE transfer_batch (
	id VARCHAR(36) NOT NULL, 
	account_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	created_by VARCHAR(120) NOT NULL, 
	execution_date DATE NOT NULL, 
	version VARCHAR(20) NOT NULL, 
	items JSON NOT NULL, 
	total NUMERIC(14, 2) NOT NULL, 
	filename VARCHAR(120) NOT NULL, 
	xml TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(account_id) REFERENCES bank_account (id) ON DELETE CASCADE
);

CREATE TABLE contract_value (
	id VARCHAR(36) NOT NULL, 
	contract_id VARCHAR(36) NOT NULL, 
	at DATE NOT NULL, 
	label VARCHAR(60) NOT NULL, 
	value NUMERIC(16, 2) NOT NULL, 
	document_id VARCHAR(36), 
	state VARCHAR(10) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_contract_value UNIQUE (contract_id, at, label, document_id), 
	FOREIGN KEY(contract_id) REFERENCES contract (id) ON DELETE CASCADE
);

CREATE INDEX ix_contract_value_contract_id ON contract_value (contract_id);

CREATE TABLE document (
	id VARCHAR(36) NOT NULL, 
	space_id VARCHAR(36), 
	owner_app VARCHAR(20) NOT NULL, 
	title VARCHAR(300) NOT NULL, 
	status VARCHAR(10) NOT NULL, 
	doc_type_id VARCHAR(36), 
	correspondent_id VARCHAR(36), 
	doc_date DATE, 
	amount NUMERIC(14, 2), 
	currency VARCHAR(3), 
	due_date DATE, 
	asn INTEGER, 
	paper_location VARCHAR(120), 
	destroy_after DATE, 
	fields JSON NOT NULL, 
	suggestions JSON NOT NULL, 
	text TEXT, 
	text_source VARCHAR(20), 
	note TEXT, 
	source VARCHAR(10) NOT NULL, 
	created_by VARCHAR(120) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(space_id) REFERENCES space (id) ON DELETE RESTRICT, 
	FOREIGN KEY(doc_type_id) REFERENCES doc_type (id) ON DELETE SET NULL, 
	FOREIGN KEY(correspondent_id) REFERENCES correspondent (id) ON DELETE SET NULL, 
	UNIQUE (asn)
);

CREATE INDEX ix_document_space_id ON document (space_id);

CREATE TABLE group_access (
	space_id VARCHAR(36) NOT NULL, 
	group_id VARCHAR(36) NOT NULL, 
	access VARCHAR(5) NOT NULL, 
	PRIMARY KEY (space_id, group_id), 
	FOREIGN KEY(space_id) REFERENCES space (id) ON DELETE CASCADE, 
	FOREIGN KEY(group_id) REFERENCES access_group (id) ON DELETE CASCADE
);

CREATE TABLE membership (
	space_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	access VARCHAR(5) NOT NULL, 
	PRIMARY KEY (space_id, user_id), 
	FOREIGN KEY(space_id) REFERENCES space (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES app_user (id) ON DELETE CASCADE
);

CREATE TABLE recipient_variant (
	id SERIAL NOT NULL, 
	variant VARCHAR(200) NOT NULL, 
	space_id VARCHAR(36) NOT NULL, 
	count INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_recipient_variant UNIQUE (variant, space_id), 
	FOREIGN KEY(space_id) REFERENCES space (id) ON DELETE CASCADE
);

CREATE INDEX ix_recipient_variant_space_id ON recipient_variant (space_id);

CREATE TABLE chunk (
	id SERIAL NOT NULL, 
	document_id VARCHAR(36) NOT NULL, 
	n INTEGER NOT NULL, 
	text TEXT NOT NULL, 
	vector BYTEA NOT NULL, 
	model VARCHAR(120) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(document_id) REFERENCES document (id) ON DELETE CASCADE
);

CREATE INDEX ix_chunk_document_id ON chunk (document_id);

CREATE TABLE contract_doc (
	contract_id VARCHAR(36) NOT NULL, 
	document_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (contract_id, document_id), 
	FOREIGN KEY(contract_id) REFERENCES contract (id) ON DELETE CASCADE, 
	FOREIGN KEY(document_id) REFERENCES document (id) ON DELETE CASCADE
);

CREATE TABLE document_link (
	document_id VARCHAR(36) NOT NULL, 
	target_id VARCHAR(36) NOT NULL, 
	kind VARCHAR(20) NOT NULL, 
	PRIMARY KEY (document_id, target_id, kind), 
	FOREIGN KEY(document_id) REFERENCES document (id) ON DELETE CASCADE, 
	FOREIGN KEY(target_id) REFERENCES document (id) ON DELETE CASCADE
);

CREATE INDEX ix_document_link_target_id ON document_link (target_id);

CREATE TABLE document_tag (
	document_id VARCHAR(36) NOT NULL, 
	tag_id VARCHAR(36) NOT NULL, 
	source VARCHAR(10) NOT NULL, 
	PRIMARY KEY (document_id, tag_id), 
	FOREIGN KEY(document_id) REFERENCES document (id) ON DELETE CASCADE, 
	FOREIGN KEY(tag_id) REFERENCES tag (id) ON DELETE CASCADE
);

CREATE TABLE mail_ref (
	document_id VARCHAR(36) NOT NULL, 
	mailbox_id VARCHAR(36) NOT NULL, 
	uid INTEGER NOT NULL, 
	uid_validity INTEGER, 
	message_id VARCHAR(300), 
	part VARCHAR(10) NOT NULL, 
	PRIMARY KEY (document_id), 
	FOREIGN KEY(document_id) REFERENCES document (id) ON DELETE CASCADE, 
	FOREIGN KEY(mailbox_id) REFERENCES mailbox (id) ON DELETE CASCADE
);

CREATE TABLE payment_link (
	id VARCHAR(36) NOT NULL, 
	txn_id VARCHAR(36) NOT NULL, 
	document_id VARCHAR(36) NOT NULL, 
	state VARCHAR(10) NOT NULL, 
	score INTEGER NOT NULL, 
	reasons JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	decided_by VARCHAR(120), 
	PRIMARY KEY (id), 
	FOREIGN KEY(txn_id) REFERENCES bank_txn (id) ON DELETE CASCADE, 
	FOREIGN KEY(document_id) REFERENCES document (id) ON DELETE CASCADE
);

CREATE INDEX ix_payment_link_document_id ON payment_link (document_id);

CREATE INDEX ix_payment_link_txn_id ON payment_link (txn_id);

CREATE TABLE reminder (
	id VARCHAR(36) NOT NULL, 
	document_id VARCHAR(36) NOT NULL, 
	created_by VARCHAR(36), 
	day DATE NOT NULL, 
	hour INTEGER NOT NULL, 
	message TEXT, 
	recipients JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	sent_at TIMESTAMP WITH TIME ZONE, 
	result JSON, 
	PRIMARY KEY (id), 
	FOREIGN KEY(document_id) REFERENCES document (id) ON DELETE CASCADE
);

CREATE INDEX ix_reminder_day ON reminder (day);

CREATE INDEX ix_reminder_document_id ON reminder (document_id);

CREATE TABLE stored_file (
	id VARCHAR(36) NOT NULL, 
	document_id VARCHAR(36) NOT NULL, 
	role VARCHAR(10) NOT NULL, 
	version INTEGER NOT NULL, 
	filename VARCHAR(255) NOT NULL, 
	content_type VARCHAR(120) NOT NULL, 
	size_bytes INTEGER NOT NULL, 
	sha256 VARCHAR(64) NOT NULL, 
	storage_key VARCHAR(300) NOT NULL, 
	check_result VARCHAR(10), 
	check_detail JSON, 
	pages INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(document_id) REFERENCES document (id) ON DELETE CASCADE
);
