FROM alpine:3.24

# Track security updates within the pinned Alpine release.
# hadolint ignore=DL3018
RUN apk add --no-cache \
    apache2 \
    curl \
    imagemagick \
    php84 \
    php84-apache2 \
    php84-ctype \
    php84-curl \
    php84-dom \
    php84-ftp \
    php84-gd \
    php84-iconv \
    php84-mbstring \
    php84-mysqli \
    php84-opcache \
    php84-openssl \
    php84-pgsql \
    php84-sqlite3 \
    php84-tokenizer \
    php84-xml \
    php84-zip \
    su-exec \
    && ln -s php84 /usr/bin/php

# Download and verify phpBB.
ENV PHPBB_VERSION=3.3.19
ENV PHPBB_SHA256=66f35fa3d9bf3b90269205bbb281e1156727a0014eea344fe15f9c7376b78c66

LABEL maintainer="Dmitry Seleznyov <selim013@gmail.com>" \
    org.opencontainers.image.title="phpBB" \
    org.opencontainers.image.description="Alpine Linux based phpBB Docker image" \
    org.opencontainers.image.source="https://github.com/selim13/docker-phpbb" \
    org.opencontainers.image.url="https://hub.docker.com/r/selim13/phpbb" \
    org.opencontainers.image.authors="Dmitry Seleznyov <selim013@gmail.com>" \
    org.opencontainers.image.version="${PHPBB_VERSION}"

WORKDIR /tmp

RUN curl -fsSL -o phpbb.tar.bz2 \
      "https://download.phpbb.com/pub/release/3.3/${PHPBB_VERSION}/phpBB-${PHPBB_VERSION}.tar.bz2" \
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
COPY php/php.ini php/php-cli.ini /etc/php84/
COPY php/conf.d/* /etc/php84/conf.d/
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