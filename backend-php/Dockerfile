FROM php:8.3-apache-bookworm AS base
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
WORKDIR /var/www/html
COPY composer.json policy.php ./
RUN php -r '$c=json_decode(file_get_contents("composer.json"),true); unset($c["require-dev"]); file_put_contents("composer.json",json_encode($c));'
RUN composer install --no-dev --no-interaction
FROM php:8.3-apache-bookworm
WORKDIR /var/www/html
COPY --from=base /var/www/html/ ./
COPY public public
RUN mkdir /state && chown www-data /state && sed -i 's@DocumentRoot /var/www/html@DocumentRoot /var/www/html/public@' /etc/apache2/sites-available/000-default.conf && echo 'FallbackResource /index.php' > /etc/apache2/conf-enabled/routes.conf
