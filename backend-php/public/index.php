<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';
header('Content-Type: application/json');
header('Cache-Control: no-store');
function reply(mixed $data,int $code=200): never {
    http_response_code($code);
    echo json_encode($data, JSON_THROW_ON_ERROR);
    exit;
}
function fail(string $reason,int $status): never {reply(['error'=>$reason],$status);}
set_exception_handler(function(Throwable $e){error_log($e->getMessage());fail('Service unavailable',503);});
$origin=$_SERVER['HTTP_ORIGIN']??'';
if ($origin!=='') {
    if ($origin!==(getenv('APP_ORIGIN')?:'http://localhost:4200')) fail('Origin denied',403);
    header("Access-Control-Allow-Origin: $origin");
    header('Vary: Origin');
    header('Access-Control-Allow-Credentials: true');
    header('Access-Control-Allow-Headers: Content-Type');
    header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
}
$m=$_SERVER['REQUEST_METHOD'];
$p=explode('?',$_SERVER['REQUEST_URI'])[0];
if ($m==='OPTIONS') reply(null,204);
if (!str_starts_with($p,'/api/')) fail('Unknown route',404);
$p=substr($p,4);
$ml=getenv('ML_URL')?:'http://127.0.0.1:5000';
if ($p==='/health' && $m==='GET') {
    $health=@file_get_contents($ml.'/health');
    if (!$health) fail('Model offline',503);
    reply(['service'=>'php','model'=>json_decode($health,true)]);
}
session_start(['cookie_httponly'=>true,'cookie_samesite'=>'Lax','use_strict_mode'=>true,
    'cookie_secure'=>str_starts_with($origin?:strval(getenv('APP_ORIGIN')),'https://')]);
$db=new PDO('sqlite:'.(getenv('DB_PATH')?:dirname(__DIR__).'/app.sqlite'));
$db->exec('PRAGMA busy_timeout=5000');
$db->exec('CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, hash TEXT NOT NULL)');
$db->exec('CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY, owner TEXT, route TEXT, label TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)');
$raw=file_get_contents('php://input',false,null,0,16385);
if (strlen($raw)>16384) fail('Request too large',413);
if ($m==='POST') {
    if (strtolower(trim(explode(';',$_SERVER['CONTENT_TYPE']??'')[0]))!=='application/json') fail('JSON required',415);
    $data=json_decode($raw,true);
    if (!is_array($data)) fail('Invalid JSON',400);
    if ($p==='/logout') {session_destroy();reply(['ok'=>true]);}
    if (in_array($p,['/register','/login'],true)) {
        $name=$data['name']??null;
        $pass=$data['password']??null;
        if (!validAccount($name,$pass)) fail('Use 3–32 lowercase letters, digits, _ or - and a 10–72 byte password',422);
        if ($p==='/register') {
            $q=$db->prepare('INSERT OR IGNORE INTO users VALUES(?,?)');
            $q->execute([$name,password_hash($pass,PASSWORD_DEFAULT)]);
            if (!$q->rowCount()) fail('Username taken',409);
            reply(['registered'=>$name],201);
        }
        $q=$db->prepare('SELECT hash FROM users WHERE name=?');
        $q->execute([$name]);
        if (!password_verify($pass,(string)$q->fetchColumn())) fail('Invalid credentials',401);
        session_regenerate_id(true);
        $_SESSION['name']=$name;
        reply(['name'=>$name]);
    }
}
$user=$_SESSION['name']??null;
session_write_close();
if (!$user) fail('Please sign in',401);
if ($m==='GET' && $p==='/results') {
    $q=$db->prepare('SELECT id,route,label,created FROM results WHERE owner=? ORDER BY id DESC LIMIT 20');
    $q->execute([$user]);
    reply(['name'=>$user,'items'=>$q->fetchAll(PDO::FETCH_ASSOC)]);
}
if (!allowedModelRoute($m,$p)) fail('Unknown route',404);
$url=$ml.$p;
if ($p==='/forecast/players') $url.='?'.http_build_query(array_intersect_key($_GET,['q'=>1,'edition'=>1]));
$ctx=stream_context_create(['http'=>['method'=>$m,'header'=>'Content-Type: application/json','content'=>$m==='POST'?$raw:'',
    'timeout'=>45,'ignore_errors'=>true,'follow_location'=>0]]);
$body=@file_get_contents($url,false,$ctx);
if (!$body || !is_array($result=json_decode($body,true))) fail('Model unavailable',502);
$status=(int)explode(' ',$http_response_header[0])[1];
if ($status===200 && isset($result['prediction'])) {
    $db->prepare('INSERT INTO results(owner,route,label) VALUES(?,?,?)')->execute([$user,$p,$result['prediction']]);
    $result['result_id']=(int)$db->lastInsertId();
}
reply($result,$status);
