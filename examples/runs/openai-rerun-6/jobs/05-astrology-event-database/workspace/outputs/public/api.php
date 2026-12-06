<?php
declare(strict_types=1);
ini_set('display_errors','0');
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
function fail($message,$code=400) {
    http_response_code($code); echo json_encode(['error'=>$message]); exit;
}
function done($value) {
    echo json_encode($value, JSON_THROW_ON_ERROR); exit;
}
function num($s) {
    if (!is_scalar($s) || !preg_match('/^[1-9]\d{0,9}$/D',(string)$s) || (float)$s>2147483647)
        fail('Invalid identifier.');
    return (int)$s;
}
function day($s) {
    if (!is_string($s) || !preg_match('/^([1-9]\d{3})-(\d\d)-(\d\d)$/D',$s,$m)
        || !checkdate((int)$m[2],(int)$m[3],(int)$m[1])) fail('Enter a valid date.');
    return $s;
}
try {
    $c=require dirname(__DIR__).'/db-config.php';
    $db=new PDO($c['dsn'],$c['user'],$c['password'],[
        PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES=>false]);
    $a=$_GET['action']??'';
    if ($_SERVER['REQUEST_METHOD']==='GET') {
        if ($a==='lookups') {
            $out=[];
            foreach (['event_types'=>'type_name','celestial_bodies'=>'body_name','zodiac_signs'=>'sign_name'] as $t=>$col)
                $out[$t]=$db->query("SELECT id,$col AS label FROM $t ORDER BY $col")->fetchAll();
            done($out);
        }
        if ($a==='get') {
            $q=$db->prepare('SELECT * FROM events WHERE id=?');
            $q->execute([num($_GET['id']??'')]);
            $r=$q->fetch(); if (!$r) fail('Event not found.',404); done($r);
        }
        if ($a==='search') {
            $w=[]; $v=[];
            foreach (['type'=>'e.event_type_id =','from'=>'e.event_date >=','to'=>'e.event_date <='] as $k=>$op) {
                if (($_GET[$k]??'')==='') continue;
                $w[]=$op.' ?'; $v[]=$k==='type'?num($_GET[$k]):day($_GET[$k]);
            }
            if (!empty($_GET['from']) && !empty($_GET['to']) && $_GET['from']>$_GET['to']) fail('End date precedes start date.');
            if (isset($_GET['after'])) {
                $id=num($_GET['after']); $d=day($_GET['day']??''); $t=$_GET['clock']??'';
                if ($t==='') {
                    $w[]='(e.event_date>? OR (e.event_date=? AND (e.event_time IS NOT NULL OR e.id>?)))';
                    array_push($v,$d,$d,$id);
                } else {
                    if (!is_string($t)||!preg_match('/^(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d$/D',$t)) fail('Invalid cursor.');
                    $w[]='(e.event_date>? OR (e.event_date=? AND (e.event_time>? OR (e.event_time=? AND e.id>?))))';
                    array_push($v,$d,$d,$t,$t,$id);
                }
            }
            $q=$db->prepare('SELECT e.id,e.event_date,e.event_time,t.type_name,b.body_name,z.sign_name,e.description,e.significance,e.visibility
                FROM events e JOIN event_types t ON t.id=e.event_type_id
                LEFT JOIN celestial_bodies b ON b.id=e.celestial_body_id LEFT JOIN zodiac_signs z ON z.id=e.zodiac_sign_id '
                .($w?'WHERE '.implode(' AND ',$w):'').' ORDER BY e.event_date,e.event_time,e.id LIMIT 51');
            $q->execute($v); $r=$q->fetchAll(); done(['more'=>count($r)>50,'rows'=>array_slice($r,0,50)]);
        }
        fail('Unknown action.',404);
    }
    if ($_SERVER['REQUEST_METHOD']!=='POST') fail('Method not allowed.',405);
    // Custom header + no CORS permission prevents cross-site form writes.
    if (($_SERVER['HTTP_X_EVENT_EDITOR']??'')!=='1') fail('Editor header required.',403);
    if ($a==='delete') {
        $q=$db->prepare('DELETE FROM events WHERE id=?'); $q->execute([num($_POST['id']??'')]);
        if (!$q->rowCount()) fail('Event already removed.',404); done(['deleted'=>true]);
    }
    if ($a!=='save') fail('Unknown action.',404);
    $fields=['event_type_id','event_date','event_time','celestial_body_id','zodiac_sign_id','description','significance','visibility'];
    $v=[];
    foreach ($fields as $k) {
        $s=$_POST[$k]??'';
        if (!is_string($s)) fail('Invalid field.');
        if ($k==='event_date') $v[]=day($s);
        elseif ($k==='event_type_id') $v[]=num($s);
        elseif ($s==='') $v[]=null;
        elseif (substr($k,-3)==='_id') $v[]=num($s);
        elseif ($k==='event_time') {
            if (!preg_match('/^(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$/D',$s)) fail('Invalid time.');
            $v[]=$s;
        } else {
            if (strlen($s)>8000) fail('Note is too long.');
            $v[]=$s;
        }
    }
    if (($_POST['id']??'')==='') {
        $q=$db->prepare('INSERT INTO events ('.implode(',',$fields).') VALUES (?,?,?,?,?,?,?,?)');
        $q->execute($v); done(['id'=>$db->lastInsertId()]);
    }
    $id=num($_POST['id']); $v[]=$id;
    $q=$db->prepare('UPDATE events SET '.implode('=?,',$fields).'=? WHERE id=?');
    $q->execute($v);
    if (!$q->rowCount()) {
        $q=$db->prepare('SELECT id FROM events WHERE id=?'); $q->execute([$id]);
        if (!$q->fetch()) fail('Event no longer exists.',404);
    }
    done(['id'=>$id]);
} catch (Throwable $e) {
    error_log('Event database: '.$e->getMessage());
    fail('Database operation failed. Check configuration and selected values.',500);
}
