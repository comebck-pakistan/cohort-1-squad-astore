
-- Profiles
CREATE TABLE public.profiles (
  id uuid PRIMARY KEY REFERENCES auth.users ON DELETE CASCADE,
  display_name text,
  exam text,
  exam_days int,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT, INSERT, UPDATE, DELETE ON public.profiles TO authenticated;
GRANT ALL ON public.profiles TO service_role;
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
CREATE POLICY "own profile read" ON public.profiles FOR SELECT USING (auth.uid() = id);
CREATE POLICY "own profile insert" ON public.profiles FOR INSERT WITH CHECK (auth.uid() = id);
CREATE POLICY "own profile update" ON public.profiles FOR UPDATE USING (auth.uid() = id);

CREATE OR REPLACE FUNCTION public.handle_new_user() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
  INSERT INTO public.profiles (id, display_name)
  VALUES (NEW.id, COALESCE(NEW.raw_user_meta_data->>'display_name', split_part(NEW.email,'@',1)))
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END; $$;

CREATE TRIGGER on_auth_user_created AFTER INSERT ON auth.users
FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- Mock tests (public catalog)
CREATE TABLE public.mock_tests (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  exam text NOT NULL,
  title text NOT NULL,
  description text,
  duration_minutes int NOT NULL DEFAULT 30,
  questions jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT ON public.mock_tests TO anon, authenticated;
GRANT ALL ON public.mock_tests TO service_role;
ALTER TABLE public.mock_tests ENABLE ROW LEVEL SECURITY;
CREATE POLICY "mock tests readable" ON public.mock_tests FOR SELECT USING (true);

-- Attempts
CREATE TABLE public.test_attempts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users ON DELETE CASCADE,
  test_id uuid NOT NULL REFERENCES public.mock_tests ON DELETE CASCADE,
  score int NOT NULL,
  total int NOT NULL,
  answers jsonb NOT NULL,
  topic_stats jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT, INSERT, UPDATE, DELETE ON public.test_attempts TO authenticated;
GRANT ALL ON public.test_attempts TO service_role;
ALTER TABLE public.test_attempts ENABLE ROW LEVEL SECURITY;
CREATE POLICY "own attempts" ON public.test_attempts FOR ALL
  USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

-- Chat messages
CREATE TABLE public.chat_messages (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users ON DELETE CASCADE,
  role text NOT NULL CHECK (role IN ('user','assistant','system')),
  content text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT, INSERT, DELETE ON public.chat_messages TO authenticated;
GRANT ALL ON public.chat_messages TO service_role;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;
CREATE POLICY "own chat" ON public.chat_messages FOR ALL
  USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE INDEX chat_messages_user_created ON public.chat_messages(user_id, created_at);

-- Diagnostic results (weak areas)
CREATE TABLE public.diagnostics (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users ON DELETE CASCADE,
  exam text NOT NULL,
  answers jsonb NOT NULL,
  report jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT, INSERT, DELETE ON public.diagnostics TO authenticated;
GRANT ALL ON public.diagnostics TO service_role;
ALTER TABLE public.diagnostics ENABLE ROW LEVEL SECURITY;
CREATE POLICY "own diagnostics" ON public.diagnostics FOR ALL
  USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

-- Seed mock tests
INSERT INTO public.mock_tests (exam, title, description, duration_minutes, questions) VALUES
('MDCAT', 'MDCAT Biology Basics', 'Cell biology, genetics, physiology fundamentals.', 15,
'[
 {"q":"Which organelle is the powerhouse of the cell?","options":["Nucleus","Mitochondria","Ribosome","Golgi apparatus"],"answer":1,"topic":"Cell Biology"},
 {"q":"DNA replication is described as:","options":["Conservative","Semi-conservative","Dispersive","Fragmented"],"answer":1,"topic":"Genetics"},
 {"q":"Which blood cells fight infection?","options":["Red blood cells","White blood cells","Platelets","Plasma"],"answer":1,"topic":"Physiology"},
 {"q":"Photosynthesis primarily occurs in:","options":["Mitochondria","Chloroplasts","Vacuole","Ribosome"],"answer":1,"topic":"Cell Biology"},
 {"q":"A gene is a segment of:","options":["Protein","RNA","DNA","Lipid"],"answer":2,"topic":"Genetics"}
]'::jsonb),
('ECAT', 'ECAT Math Warm-up', 'Algebra, trigonometry, calculus warm-up questions.', 15,
'[
 {"q":"Value of sin(90°)?","options":["0","1","-1","0.5"],"answer":1,"topic":"Trigonometry"},
 {"q":"Derivative of x^2 is:","options":["x","2x","x^2","2"],"answer":1,"topic":"Calculus"},
 {"q":"Solve 2x+4=10:","options":["2","3","4","6"],"answer":1,"topic":"Algebra"},
 {"q":"log(1) equals:","options":["0","1","10","undefined"],"answer":0,"topic":"Algebra"},
 {"q":"Integral of 1 dx is:","options":["0","x","x^2","ln x"],"answer":1,"topic":"Calculus"}
]'::jsonb),
('NET', 'NUST NET Physics Starter', 'Mechanics and electricity refresher.', 15,
'[
 {"q":"SI unit of force is:","options":["Joule","Newton","Watt","Pascal"],"answer":1,"topic":"Mechanics"},
 {"q":"Ohm''s law: V = ?","options":["IR","I/R","R/I","I+R"],"answer":0,"topic":"Electricity"},
 {"q":"Acceleration due to gravity (approx):","options":["9.8 m/s^2","1.6 m/s^2","5 m/s^2","20 m/s^2"],"answer":0,"topic":"Mechanics"},
 {"q":"Unit of electric current:","options":["Volt","Ampere","Ohm","Coulomb"],"answer":1,"topic":"Electricity"},
 {"q":"Work done = ?","options":["F*d","F/d","m*a","v*t"],"answer":0,"topic":"Mechanics"}
]'::jsonb);
