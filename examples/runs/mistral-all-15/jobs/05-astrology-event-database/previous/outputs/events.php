
<?php
header('Content-Type: application/json');

$servername = "localhost";
$username = "root";
$password = "";
$dbname = "astrology_events";

$conn = new mysqli($servername, $username, $password, $dbname);

if ($conn->connect_error) {
    die(json_encode(['success' => false, 'message' => 'Connection failed: ' . $conn->connect_error]));
}

$action = $_GET['action'] ?? '';

switch ($action) {
    case 'get':
        $sql = "SELECT e.*, et.type_name, cb.body_name, zs.sign_name
                FROM events e
                JOIN event_types et ON e.event_type_id = et.id
                JOIN celestial_bodies cb ON e.celestial_body_id = cb.id
                JOIN zodiac_signs zs ON e.zodiac_sign_id = zs.id
                ORDER BY e.event_date, e.event_time";
        $result = $conn->query($sql);
        $events = [];
        if ($result->num_rows > 0) {
            while($row = $result->fetch_assoc()) {
                $events[] = $row;
            }
        }
        echo json_encode($events);
        break;

    case 'create':
        $event_type_id = $_POST['event-type'];
        $event_date = $_POST['event-date'];
        $event_time = $_POST['event-time'] ?? null;
        $celestial_body_id = $_POST['celestial-body'];
        $zodiac_sign_id = $_POST['zodiac-sign'];
        $description = $_POST['description'];
        $significance = $_POST['significance'];
        $visibility = $_POST['visibility'];

        $sql = "INSERT INTO events (event_type_id, event_date, event_time, celestial_body_id, zodiac_sign_id, description, significance, visibility)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)";
        $stmt = $conn->prepare($sql);
        $stmt->bind_param("isssssss", $event_type_id, $event_date, $event_time, $celestial_body_id, $zodiac_sign_id, $description, $significance, $visibility);

        if ($stmt->execute()) {
            echo json_encode(['success' => true]);
        } else {
            echo json_encode(['success' => false, 'message' => $stmt->error]);
        }
        break;

    case 'update':
        $id = $_POST['event-id'];
        $event_type_id = $_POST['event-type'];
        $event_date = $_POST['event-date'];
        $event_time = $_POST['event-time'] ?? null;
        $celestial_body_id = $_POST['celestial-body'];
        $zodiac_sign_id = $_POST['zodiac-sign'];
        $description = $_POST['description'];
        $significance = $_POST['significance'];
        $visibility = $_POST['visibility'];

        $sql = "UPDATE events SET event_type_id=?, event_date=?, event_time=?, celestial_body_id=?, zodiac_sign_id=?, description=?, significance=?, visibility=?
                WHERE id=?";
        $stmt = $conn->prepare($sql);
        $stmt->bind_param("isssssssi", $event_type_id, $event_date, $event_time, $celestial_body_id, $zodiac_sign_id, $description, $significance, $visibility, $id);

        if ($stmt->execute()) {
            echo json_encode(['success' => true]);
        } else {
            echo json_encode(['success' => false, 'message' => $stmt->error]);
        }
        break;

    case 'delete':
        $id = $_GET['id'];
        $sql = "DELETE FROM events WHERE id=?";
        $stmt = $conn->prepare($sql);
        $stmt->bind_param("i", $id);

        if ($stmt->execute()) {
            echo json_encode(['success' => true]);
        } else {
            echo json_encode(['success' => false, 'message' => $stmt->error]);
        }
        break;

    case 'search':
        $event_type_id = $_GET['search-event-type'] ?? null;
        $start_date = $_GET['start-date'] ?? null;
        $end_date = $_GET['end-date'] ?? null;

        $sql = "SELECT e.*, et.type_name, cb.body_name, zs.sign_name
                FROM events e
                JOIN event_types et ON e.event_type_id = et.id
                JOIN celestial_bodies cb ON e.celestial_body_id = cb.id
                JOIN zodiac_signs zs ON e.zodiac_sign_id = zs.id
                WHERE 1=1";

        if ($event_type_id) {
            $sql .= " AND e.event_type_id = ?";
        }

        if ($start_date) {
            $sql .= " AND e.event_date >= ?";
        }

        if ($end_date) {
            $sql .= " AND e.event_date <= ?";
        }

        $sql .= " ORDER BY e.event_date, e.event_time";

        $stmt = $conn->prepare($sql);

        if ($event_type_id && $start_date && $end_date) {
            $stmt->bind_param("iss", $event_type_id, $start_date, $end_date);
        } elseif ($event_type_id && $start_date) {
            $stmt->bind_param("is", $event_type_id, $start_date);
        } elseif ($event_type_id && $end_date) {
            $stmt->bind_param("is", $event_type_id, $end_date);
        } elseif ($event_type_id) {
            $stmt->bind_param("i", $event_type_id);
        } elseif ($start_date && $end_date) {
            $stmt->bind_param("ss", $start_date, $end_date);
        } elseif ($start_date) {
            $stmt->bind_param("s", $start_date);
        } elseif ($end_date) {
            $stmt->bind_param("s", $end_date);
        }

        $stmt->execute();
        $result = $stmt->get_result();
        $events = [];
        if ($result->num_rows > 0) {
            while($row = $result->fetch_assoc()) {
                $events[] = $row;
            }
        }
        echo json_encode($events);
        break;

    default:
        echo json_encode(['success' => false, 'message' => 'Invalid action']);
        break;
}

$conn->close();
?>
