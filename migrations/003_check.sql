ALTER TABLE orders ADD CONSTRAINT total_positive CHECK (total_cents > 0);
