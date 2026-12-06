
-- MySQL dump for astrology_events database

-- Create database
CREATE DATABASE IF NOT EXISTS astrology_events;
USE astrology_events;

-- Create tables
CREATE TABLE IF NOT EXISTS event_types (
    id INT AUTO_INCREMENT PRIMARY KEY,
    type_name VARCHAR(255) NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS celestial_bodies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    body_name VARCHAR(255) NOT NULL,
    symbol VARCHAR(10),
    orbital_period_days INT
);

CREATE TABLE IF NOT EXISTS zodiac_signs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sign_name VARCHAR(255) NOT NULL,
    element VARCHAR(50),
    modality VARCHAR(50),
    ruling_planet_id INT,
    FOREIGN KEY (ruling_planet_id) REFERENCES celestial_bodies(id)
);

CREATE TABLE IF NOT EXISTS events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_type_id INT NOT NULL,
    event_date DATE NOT NULL,
    event_time TIME,
    celestial_body_id INT NOT NULL,
    zodiac_sign_id INT NOT NULL,
    description TEXT,
    significance VARCHAR(255),
    visibility VARCHAR(255),
    FOREIGN KEY (event_type_id) REFERENCES event_types(id),
    FOREIGN KEY (celestial_body_id) REFERENCES celestial_bodies(id),
    FOREIGN KEY (zodiac_sign_id) REFERENCES zodiac_signs(id)
);

-- Create indexes
CREATE INDEX idx_events_event_date ON events(event_date);
CREATE INDEX idx_events_event_type_id ON events(event_type_id);
CREATE INDEX idx_events_celestial_body_id ON events(celestial_body_id);

-- Insert data into event_types
INSERT INTO event_types (id, type_name, description) VALUES
(1, 'Solar Eclipse', NULL),
(2, 'Lunar Eclipse', NULL),
(3, 'Mercury Retrograde', NULL),
(4, 'Mercury Direct', NULL),
(5, 'Venus Ingress', NULL),
(6, 'Mars Ingress', NULL),
(7, 'Jupiter Ingress', NULL),
(8, 'Saturn Retrograde', NULL),
(9, 'Venus Retrograde', NULL),
(10, 'Venus Direct', NULL),
(11, 'Mars Retrograde', NULL),
(12, 'Neptune Retrograde', NULL),
(13, 'Pluto Ingress', NULL),
(14, 'New Moon', NULL),
(15, 'Full Moon', NULL),
(16, 'Jupiter Retrograde', NULL),
(17, 'Uranus Retrograde', NULL),
(18, 'Spring Equinox', NULL),
(19, 'Summer Solstice', NULL),
(20, 'Autumn Equinox', NULL),
(21, 'Winter Solstice', NULL),
(22, 'Saturn Direct', NULL);

-- Insert data into celestial_bodies
INSERT INTO celestial_bodies (id, body_name, symbol, orbital_period_days) VALUES
(1, 'Sun', NULL, NULL),
(2, 'Moon', NULL, NULL),
(3, 'Mercury', NULL, NULL),
(4, 'Venus', NULL, NULL),
(5, 'Mars', NULL, NULL),
(6, 'Jupiter', NULL, NULL),
(7, 'Saturn', NULL, NULL),
(8, 'Neptune', NULL, NULL),
(9, 'Pluto', NULL, NULL),
(10, 'Uranus', NULL, NULL);

-- Insert data into zodiac_signs
INSERT INTO zodiac_signs (id, sign_name, element, modality, ruling_planet_id) VALUES
(1, 'Aries', NULL, NULL, NULL),
(2, 'Libra', NULL, NULL, NULL),
(3, 'Gemini', NULL, NULL, NULL),
(4, 'Pisces', NULL, NULL, NULL),
(5, 'Virgo', NULL, NULL, NULL),
(6, 'Leo', NULL, NULL, NULL),
(7, 'Aquarius', NULL, NULL, NULL),
(8, 'Capricorn', NULL, NULL, NULL),
(9, 'Taurus', NULL, NULL, NULL),
(10, 'Cancer', NULL, NULL, NULL),
(11, 'Sagittarius', NULL, NULL, NULL);

-- Insert data into events
INSERT INTO events (id, event_type_id, event_date, event_time, celestial_body_id, zodiac_sign_id, description, significance, visibility) VALUES
(1, 1, '2024-04-08', '18:17:00', 1, 1, 'Total solar eclipse visible across North America', 'Major - New beginnings and transformation', 'North America'),
(2, 2, '2024-03-25', '07:00:00', 2, 2, 'Penumbral lunar eclipse', 'Moderate - Relationship insights', 'Europe/Africa/Americas'),
(3, 3, '2024-04-01', NULL, 3, 1, 'Mercury stations retrograde', 'Communication disruptions begin', 'Global'),
(4, 4, '2024-04-25', NULL, 3, 1, 'Mercury stations direct', 'Communication clarity returns', 'Global'),
(5, 5, '2024-04-05', '00:00:00', 4, 1, 'Venus enters Aries', 'Passionate romantic energy', 'Global'),
(6, 6, '2024-04-30', '00:00:00', 5, 1, 'Mars enters home sign Aries', 'Heightened energy and drive', 'Global'),
(7, 7, '2024-05-25', '00:00:00', 6, 3, 'Jupiter enters Gemini for 1 year', 'Expansion in communication and learning', 'Global'),
(8, 8, '2024-06-29', NULL, 7, 4, 'Saturn stations retrograde', 'Review of boundaries and responsibilities', 'Global'),
(9, 1, '2024-10-02', '18:45:00', 1, 2, 'Annular solar eclipse', 'Major - Partnership focus', 'South America'),
(10, 2, '2024-09-18', '02:34:00', 2, 4, 'Partial lunar eclipse', 'Moderate - Spiritual insights', 'Americas/Europe/Africa'),
(11, 3, '2024-08-05', NULL, 3, 5, 'Mercury stations retrograde in home sign', 'Detailed review and analysis period', 'Global'),
(12, 4, '2024-08-28', NULL, 3, 6, 'Mercury stations direct', 'Forward momentum resumes', 'Global'),
(13, 9, '2024-03-01', NULL, 4, 1, 'Venus stations retrograde', 'Review of values and relationships', 'Global'),
(14, 10, '2024-04-12', NULL, 4, 4, 'Venus stations direct', 'Relationship clarity emerges', 'Global'),
(15, 11, '2024-12-06', NULL, 5, 6, 'Mars stations retrograde', 'Action review period begins', 'Global'),
(16, 12, '2024-07-02', NULL, 8, 4, 'Neptune stations retrograde', 'Dreams and illusions under review', 'Global'),
(17, 13, '2024-01-20', '00:00:00', 9, 7, 'Pluto re-enters Aquarius', 'Generational transformation continues', 'Global'),
(18, 14, '2024-01-11', '11:57:00', 2, 8, 'New Moon in Capricorn', 'Setting career intentions', 'Global'),
(19, 15, '2024-01-25', '17:54:00', 2, 6, 'Full Moon in Leo', 'Creative expression peaks', 'Global'),
(20, 14, '2024-02-09', '22:59:00', 2, 7, 'New Moon in Aquarius', 'Innovation and community focus', 'Global'),
(21, 15, '2024-02-24', '12:30:00', 2, 5, 'Full Moon in Virgo', 'Health and routine awareness', 'Global'),
(22, 16, '2024-10-09', NULL, 6, 3, 'Jupiter stations retrograde', 'Inward expansion of knowledge', 'Global'),
(23, 17, '2024-09-01', NULL, 10, 9, 'Uranus stations retrograde', 'Revolutionary changes internalized', 'Global'),
(24, 18, '2024-03-20', '03:06:00', 1, 1, 'Sun enters Aries - Vernal Equinox', 'Astrological New Year begins', 'Global'),
(25, 19, '2024-06-20', '20:51:00', 1, 10, 'Sun enters Cancer - Summer Solstice', 'Peak of light in Northern Hemisphere', 'Global'),
(26, 20, '2024-09-22', '12:44:00', 1, 2, 'Sun enters Libra - Autumnal Equinox', 'Balance of light and dark', 'Global'),
(27, 21, '2024-12-21', '09:20:00', 1, 8, 'Sun enters Capricorn - Winter Solstice', 'Shortest day in Northern Hemisphere', 'Global'),
(28, 3, '2024-11-25', NULL, 3, 11, 'Mercury stations retrograde', 'Travel and belief systems under review', 'Global'),
(29, 4, '2024-12-15', NULL, 3, 11, 'Mercury stations direct', 'Holiday communication improves', 'Global'),
(30, 22, '2024-11-15', NULL, 7, 4, 'Saturn stations direct', 'Responsibilities move forward', 'Global');
