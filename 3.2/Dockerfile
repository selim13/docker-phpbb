# Alpine 3.9 is the last branch to package PHP 7.2.
FROM alpine:3.9.6

# Use the archived package versions from this Alpine branch.
# hadolint ignore=DL3018
RUN apk add --no-cache \
    apache2 \
    curl \
    imagemagick \
    php7 \
    php7-apache2 \
    php7-ctype \
    php7-curl \
    php7-dom \
    php7-ftp \
    php7-gd \
    php7-iconv \
    php7-json \
    php7-mysqli \
    php7-opcache \
    php7-openssl \
    php7-pgsql \
    php7-sqlite3 \
    php7-tokenizer \
    php7-xml \
    php7-zlib \
    php7-zip \
    su-exec

ENV PHPBB_VERSION=3.2.11
ENV PHPBB_SHA256=e863c354554c975e38d5ffca2ebbacea3e9c317fda4c925d6da242156286ce43

LABEL maintainer="Dmitry Seleznyov <selim013@gmail.com>" \
    org.opencontainers.image.title="phpBB" \
    org.opencontainers.image.description="Alpine Linux based phpBB Docker image" \
    org.opencontainers.image.source="https://github.com/selim13/docker-phpbb" \
    org.opencontainers.image.url="https://hub.docker.com/r/selim13/phpbb" \
    org.opencontainers.image.authors="Dmitry Seleznyov <selim013@gmail.com>" \
    org.opencontainers.image.version="${PHPBB_VERSION}"

WORKDIR /tmp

RUN curl -fsSL -o phpbb.tar.bz2 \
      "https://download.phpbb.com/pub/release/3.2/${PHPBB_VERSION}/phpBB-${PHPBB_VERSION}.tar.bz2" \
    && printf '%s  phpbb.tar.bz2\n' "$PHPBB_SHA256" > phpbb.tar.bz2.sha256 \
    && sha256sum -c phpbb.tar.bz2.sha256 \
    && tar -xjf phpbb.tar.bz2 \
    && mkdir -p /phpbb/sqlite \
    && mv phpBB3 /phpbb/www \
    && rm phpbb.tar.bz2 phpbb.tar.bz2.sha256

COPY phpbb/config.php /phpbb/www/

# Configure Apache and PHP.
COPY apache2/httpd.conf /etc/apache2/
COPY apache2/conf.d/* /etc/apache2/conf.d/
COPY php/php.ini php/php-cli.ini /etc/php7/
COPY php/conf.d/* /etc/php7/conf.d/
COPY start.sh /usr/local/bin/

RUN mkdir -p /run/apache2 /phpbb/opcache \
    && chown -R apache:apache /run/apache2 /phpbb
WORKDIR /phpbb/www

# Set PHPBB_DB_PASSWD at runtime if the database requires it.
ENV PHPBB_INSTALL= \
    PHPBB_DB_DRIVER=sqlite3 \
    PHPBB_DB_HOST=/phpbb/sqlite/sqlite.db \
    PHPBB_DB_PORT= \
    PHPBB_DB_NAME= \
    PHPBB_DB_USER= \
    PHPBB_DB_TABLE_PREFIX=phpbb_ \
    PHPBB_DB_AUTOMIGRATE= \
    PHPBB_DISPLAY_LOAD_TIME= \
    PHPBB_DEBUG= \
    PHPBB_DEBUG_CONTAINER=

EXPOSE 80
CMD ["start.sh"]
