CREATE TABLE customers (
  id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  full_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE
);

CREATE TABLE recipients (
  id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  full_name TEXT NOT NULL,
  phone TEXT NOT NULL,
  UNIQUE (id, customer_id)
);

CREATE TABLE transfers (
  id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id),
  recipient_id INTEGER NOT NULL,
  amount NUMERIC(10,2) NOT NULL
    CHECK (amount BETWEEN 10 AND 1000),
  fee NUMERIC(10,2) NOT NULL CHECK (fee >= 2),
  total NUMERIC(10,2) NOT NULL CHECK (total = amount + fee),
  status TEXT NOT NULL DEFAULT 'PENDING'
    CHECK (status IN ('PENDING','PAID','FAILED','CANCELLED')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  FOREIGN KEY (recipient_id, customer_id)
    REFERENCES recipients (id, customer_id)
);
