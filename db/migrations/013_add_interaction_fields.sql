-- Enhancement 028: structured interaction fields
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS sentiment TEXT;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS topics_discussed TEXT;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS key_information TEXT;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS commitments TEXT;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS risk_signals TEXT;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS next_steps TEXT;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS process_area TEXT;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS control_owner_confirmed BOOLEAN;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS documentation_reviewed BOOLEAN;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS gaps_noted TEXT;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS design_assessment TEXT;
