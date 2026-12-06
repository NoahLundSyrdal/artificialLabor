SET NAMES utf8mb4;
SET @old_mode=@@SESSION.sql_mode;
SET SESSION sql_mode='STRICT_TRANS_TABLES,NO_BACKSLASH_ESCAPES';

CREATE TABLE event_types (
 id INT PRIMARY KEY AUTO_INCREMENT,
 type_name VARCHAR(100) NOT NULL UNIQUE,
 description TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE celestial_bodies (
 id INT PRIMARY KEY AUTO_INCREMENT,
 body_name VARCHAR(100) NOT NULL UNIQUE,
 symbol VARCHAR(8),
 orbital_period_days DECIMAL(12,3)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE zodiac_signs (
 id INT PRIMARY KEY AUTO_INCREMENT,
 sign_name VARCHAR(100) NOT NULL UNIQUE,
 element VARCHAR(12),
 modality VARCHAR(12),
 ruling_planet_id INT,
 FOREIGN KEY (ruling_planet_id) REFERENCES celestial_bodies(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE events (
 id INT PRIMARY KEY AUTO_INCREMENT,
 event_type_id INT NOT NULL,
 event_date DATE NOT NULL,
 event_time TIME,
 celestial_body_id INT,
 zodiac_sign_id INT,
 description TEXT,
 significance TEXT,
 visibility TEXT,
 FOREIGN KEY (event_type_id) REFERENCES event_types(id),
 FOREIGN KEY (celestial_body_id) REFERENCES celestial_bodies(id),
 FOREIGN KEY (zodiac_sign_id) REFERENCES zodiac_signs(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_events_chrono ON events(event_date,event_time,id);
CREATE INDEX ix_events_type_chrono ON events(event_type_id,event_date,event_time,id);
CREATE INDEX ix_events_body ON events(celestial_body_id);
CREATE INDEX ix_events_sign ON events(zodiac_sign_id);

START TRANSACTION;
INSERT INTO event_types (id,type_name) VALUES (1,'Solar Eclipse');
INSERT INTO event_types (id,type_name) VALUES (2,'Lunar Eclipse');
INSERT INTO event_types (id,type_name) VALUES (3,'Mercury Retrograde');
INSERT INTO event_types (id,type_name) VALUES (4,'Mercury Direct');
INSERT INTO event_types (id,type_name) VALUES (5,'Venus Ingress');
INSERT INTO event_types (id,type_name) VALUES (6,'Mars Ingress');
INSERT INTO event_types (id,type_name) VALUES (7,'Jupiter Ingress');
INSERT INTO event_types (id,type_name) VALUES (8,'Saturn Retrograde');
INSERT INTO event_types (id,type_name) VALUES (9,'Venus Retrograde');
INSERT INTO event_types (id,type_name) VALUES (10,'Venus Direct');
INSERT INTO event_types (id,type_name) VALUES (11,'Mars Retrograde');
INSERT INTO event_types (id,type_name) VALUES (12,'Neptune Retrograde');
INSERT INTO event_types (id,type_name) VALUES (13,'Pluto Ingress');
INSERT INTO event_types (id,type_name) VALUES (14,'New Moon');
INSERT INTO event_types (id,type_name) VALUES (15,'Full Moon');
INSERT INTO event_types (id,type_name) VALUES (16,'Jupiter Retrograde');
INSERT INTO event_types (id,type_name) VALUES (17,'Uranus Retrograde');
INSERT INTO event_types (id,type_name) VALUES (18,'Spring Equinox');
INSERT INTO event_types (id,type_name) VALUES (19,'Summer Solstice');
INSERT INTO event_types (id,type_name) VALUES (20,'Autumn Equinox');
INSERT INTO event_types (id,type_name) VALUES (21,'Winter Solstice');
INSERT INTO event_types (id,type_name) VALUES (22,'Saturn Direct');
INSERT INTO celestial_bodies (id,body_name,symbol) VALUES (1,'Sun','☉');
INSERT INTO celestial_bodies (id,body_name,symbol) VALUES (2,'Moon','☽');
INSERT INTO celestial_bodies (id,body_name,symbol) VALUES (3,'Mercury','☿');
INSERT INTO celestial_bodies (id,body_name,symbol) VALUES (4,'Venus','♀');
INSERT INTO celestial_bodies (id,body_name,symbol) VALUES (5,'Mars','♂');
INSERT INTO celestial_bodies (id,body_name,symbol) VALUES (6,'Jupiter','♃');
INSERT INTO celestial_bodies (id,body_name,symbol) VALUES (7,'Saturn','♄');
INSERT INTO celestial_bodies (id,body_name,symbol) VALUES (8,'Neptune','♆');
INSERT INTO celestial_bodies (id,body_name,symbol) VALUES (9,'Pluto','♇');
INSERT INTO celestial_bodies (id,body_name,symbol) VALUES (10,'Uranus','♅');
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (1,'Aries','Fire','Cardinal',5);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (2,'Taurus','Earth','Fixed',4);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (3,'Gemini','Air','Mutable',3);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (4,'Cancer','Water','Cardinal',2);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (5,'Leo','Fire','Fixed',1);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (6,'Virgo','Earth','Mutable',3);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (7,'Libra','Air','Cardinal',4);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (8,'Scorpio','Water','Fixed',5);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (9,'Sagittarius','Fire','Mutable',6);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (10,'Capricorn','Earth','Cardinal',7);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (11,'Aquarius','Air','Fixed',7);
INSERT INTO zodiac_signs (id,sign_name,element,modality,ruling_planet_id) VALUES (12,'Pisces','Water','Mutable',6);
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (1,1,'2024-04-08','18:17:00',1,1,'Total solar eclipse visible across North America','Major - New beginnings and transformation','North America');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (2,2,'2024-03-25','07:00:00',2,7,'Penumbral lunar eclipse','Moderate - Relationship insights','Europe/Africa/Americas');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (3,3,'2024-04-01',NULL,3,1,'Mercury stations retrograde','Communication disruptions begin','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (4,4,'2024-04-25',NULL,3,1,'Mercury stations direct','Communication clarity returns','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (5,5,'2024-04-05','00:00:00',4,1,'Venus enters Aries','Passionate romantic energy','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (6,6,'2024-04-30','00:00:00',5,1,'Mars enters home sign Aries','Heightened energy and drive','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (7,7,'2024-05-25','00:00:00',6,3,'Jupiter enters Gemini for 1 year','Expansion in communication and learning','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (8,8,'2024-06-29',NULL,7,12,'Saturn stations retrograde','Review of boundaries and responsibilities','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (9,1,'2024-10-02','18:45:00',1,7,'Annular solar eclipse','Major - Partnership focus','South America');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (10,2,'2024-09-18','02:34:00',2,12,'Partial lunar eclipse','Moderate - Spiritual insights','Americas/Europe/Africa');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (11,3,'2024-08-05',NULL,3,6,'Mercury stations retrograde in home sign','Detailed review and analysis period','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (12,4,'2024-08-28',NULL,3,5,'Mercury stations direct','Forward momentum resumes','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (13,9,'2024-03-01',NULL,4,1,'Venus stations retrograde','Review of values and relationships','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (14,10,'2024-04-12',NULL,4,12,'Venus stations direct','Relationship clarity emerges','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (15,11,'2024-12-06',NULL,5,5,'Mars stations retrograde','Action review period begins','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (16,12,'2024-07-02',NULL,8,12,'Neptune stations retrograde','Dreams and illusions under review','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (17,13,'2024-01-20','00:00:00',9,11,'Pluto re-enters Aquarius','Generational transformation continues','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (18,14,'2024-01-11','11:57:00',2,10,'New Moon in Capricorn','Setting career intentions','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (19,15,'2024-01-25','17:54:00',2,5,'Full Moon in Leo','Creative expression peaks','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (20,14,'2024-02-09','22:59:00',2,11,'New Moon in Aquarius','Innovation and community focus','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (21,15,'2024-02-24','12:30:00',2,6,'Full Moon in Virgo','Health and routine awareness','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (22,16,'2024-10-09',NULL,6,3,'Jupiter stations retrograde','Inward expansion of knowledge','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (23,17,'2024-09-01',NULL,10,2,'Uranus stations retrograde','Revolutionary changes internalized','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (24,18,'2024-03-20','03:06:00',1,1,'Sun enters Aries - Vernal Equinox','Astrological New Year begins','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (25,19,'2024-06-20','20:51:00',1,4,'Sun enters Cancer - Summer Solstice','Peak of light in Northern Hemisphere','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (26,20,'2024-09-22','12:44:00',1,7,'Sun enters Libra - Autumnal Equinox','Balance of light and dark','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (27,21,'2024-12-21','09:20:00',1,10,'Sun enters Capricorn - Winter Solstice','Shortest day in Northern Hemisphere','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (28,3,'2024-11-25',NULL,3,9,'Mercury stations retrograde','Travel and belief systems under review','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (29,4,'2024-12-15',NULL,3,9,'Mercury stations direct','Holiday communication improves','Global');
INSERT INTO events (id,event_type_id,event_date,event_time,celestial_body_id,zodiac_sign_id,description,significance,visibility) VALUES (30,22,'2024-11-15',NULL,7,12,'Saturn stations direct','Responsibilities move forward','Global');
COMMIT;
SET SESSION sql_mode=@old_mode;
