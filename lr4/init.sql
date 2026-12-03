CREATE TABLE flights (
    carrier text NOT NULL,
    flight_no integer NOT NULL,
    origin char(3) NOT NULL,
    destination char(3) NOT NULL,
    depart_at timestamp NOT NULL,
    arrive_at timestamp NOT NULL,
    price integer NOT NULL CHECK (price > 0)
);

CREATE INDEX flights_depart_idx ON flights (depart_at);
