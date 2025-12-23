-- DC 411 Database Initialization
-- Enable required extensions

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- For fuzzy text search

-- Agencies table
CREATE TABLE IF NOT EXISTS agencies (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    acronym VARCHAR(20),
    description TEXT,
    jurisdiction_areas JSONB DEFAULT '[]'::jsonb,
    website VARCHAR(500),
    phone VARCHAR(50),
    email VARCHAR(255),
    address TEXT,
    hours VARCHAR(255),
    service_request_types JSONB DEFAULT '[]'::jsonb,
    parent_agency_id VARCHAR(50) REFERENCES agencies(id),
    last_verified TIMESTAMPTZ,
    source_url VARCHAR(500),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Source documents table
CREATE TABLE IF NOT EXISTS source_documents (
    id VARCHAR(100) PRIMARY KEY,
    source_type VARCHAR(50) NOT NULL,
    url VARCHAR(1000),
    title VARCHAR(500) NOT NULL,
    content_text TEXT,
    content_hash VARCHAR(64),
    crawled_at TIMESTAMPTZ,
    last_verified TIMESTAMPTZ,
    is_authoritative BOOLEAN DEFAULT FALSE,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Document chunks for RAG
CREATE TABLE IF NOT EXISTS document_chunks (
    id VARCHAR(100) PRIMARY KEY,
    source_document_id VARCHAR(100) REFERENCES source_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    embedding vector(1536),  -- OpenAI text-embedding-3-small dimension
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Conversations
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    started_at TIMESTAMPTZ DEFAULT NOW(),
    last_message_at TIMESTAMPTZ,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- Messages
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    citations JSONB DEFAULT '[]'::jsonb,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Knowledge graph nodes
CREATE TABLE IF NOT EXISTS kg_nodes (
    id VARCHAR(100) PRIMARY KEY,
    node_type VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    properties JSONB DEFAULT '{}'::jsonb,
    source_citations JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Knowledge graph edges
CREATE TABLE IF NOT EXISTS kg_edges (
    id VARCHAR(100) PRIMARY KEY,
    edge_type VARCHAR(50) NOT NULL,
    source_node_id VARCHAR(100) REFERENCES kg_nodes(id) ON DELETE CASCADE,
    target_node_id VARCHAR(100) REFERENCES kg_nodes(id) ON DELETE CASCADE,
    properties JSONB DEFAULT '{}'::jsonb,
    source_citation JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_agencies_acronym ON agencies(acronym);
CREATE INDEX IF NOT EXISTS idx_agencies_name_trgm ON agencies USING gin(name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_document_chunks_source ON document_chunks(source_document_id);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_kg_nodes_type ON kg_nodes(node_type);
CREATE INDEX IF NOT EXISTS idx_kg_edges_source ON kg_edges(source_node_id);
CREATE INDEX IF NOT EXISTS idx_kg_edges_target ON kg_edges(target_node_id);
CREATE INDEX IF NOT EXISTS idx_kg_edges_type ON kg_edges(edge_type);

-- Vector similarity index (IVFFlat) - created after data is loaded
-- CREATE INDEX ON document_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for updated_at
CREATE TRIGGER update_agencies_updated_at
    BEFORE UPDATE ON agencies
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_kg_nodes_updated_at
    BEFORE UPDATE ON kg_nodes
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

