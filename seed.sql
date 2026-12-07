INSERT INTO customers (full_name, email) VALUES
('Rudo Moyo', 'rudo@example.com'),
('Tendai Ncube', 'tendai@example.com'),
('Farai Dube', 'farai@example.com'),
('Chipo Sibanda', 'chipo@example.com');

INSERT INTO recipients (customer_id, full_name, phone) VALUES
(1, 'Memory Moyo', '000-0001'),
(1, 'John Moyo', '000-0002'),
(2, 'Grace Ncube', '000-0003'),
(3, 'Peter Dube', '000-0004'),
(4, 'Ruth Sibanda', '000-0005');

INSERT INTO transfers
(customer_id, recipient_id, amount, fee, total, status, created_at)
VALUES
(1,1,100,3,103,'PENDING', now() - interval '2 hours'),
(1,2,50,2,52,'PAID', now() - interval '1 day'),
(1,1,200,6,206,'PAID', now() - interval '3 days'),
(2,3,10,2,12,'PENDING', now() - interval '10 minutes'),
(2,3,500,15,515,'PAID', now() - interval '2 days'),
(2,3,75,2.25,77.25,'FAILED', now() - interval '5 days'),
(3,4,1000,30,1030,'PAID', now() - interval '4 days'),
(3,4,66.67,2,68.67,'CANCELLED', now() - interval '6 days'),
(3,4,300,9,309,'PENDING', now() - interval '3 hours'),
(1,2,150,4.5,154.5,'PAID', now() - interval '40 days'),
(2,3,80,2.4,82.4,'PAID', now() - interval '45 days');
