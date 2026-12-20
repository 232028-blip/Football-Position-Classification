<?php
function validAccount(mixed $name, mixed $pass): bool {
    return is_string($name) && preg_match('/^[a-z0-9_-]{3,32}$/D',$name) === 1
        && is_string($pass) && strlen($pass)>=10 && strlen($pass)<=72;
}
function allowedModelRoute(string $method,string $path): bool {
    return ($method==='POST' && $path==='/predict') ||
        ($method==='GET' && preg_match('~^/forecast/players(?:/[0-9]{1,10}/(?:1[5-9]|2[0-2]))?$~D',$path)===1);
}
