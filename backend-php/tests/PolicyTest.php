<?php
use PHPUnit\Framework\TestCase;
final class PolicyTest extends TestCase {
    public function testAccount():void {
        self::assertTrue(validAccount('rehan_23','abcdefghijk'));
        self::assertFalse(validAccount('rehan','short'));
        self::assertFalse(validAccount([], 'abcdefghijk'));
    }
    public function testRouting():void {
        self::assertTrue(allowedModelRoute('GET','/forecast/players/123/22'));
        self::assertFalse(allowedModelRoute('GET','/forecast/players/123/23'));
        self::assertFalse(allowedModelRoute('GET','/predict'));
        self::assertTrue(allowedModelRoute('POST','/predict'));
    }
}
