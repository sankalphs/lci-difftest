CREATE TABLE item (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(20) NOT NULL, qty INT NOT NULL CHECK (qty >= 0));
INSERT INTO item(name, qty) VALUES ('bolt', 5), ('nut', 0), ('gear', 2);
