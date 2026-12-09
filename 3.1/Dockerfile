FROM alpine:3.8

RUN apk add --no-cache curl \
  imagemagick \
  apache2 \
  php5-apache2 \
  php5-cli \
  php5-ctype \
  php5-opcache \
  php5-curl \
  php5-openssl \
  php5-ftp \
  php5-mysqli \
  php5-sqlite3 \
  php5-pgsql \
  php5-json \
  php5-xml \
  php5-zlib \
  php5-zip \
  php5-gd \
  su-exec

### phpBB
ENV PHPBB_VERSION 3.1.12
ENV PHPBB_SHA256 '14476397931bc73642a2144430b7ed45db75bcd51369b0115ca34c755602fb65'

LABEL maintainer="Dmitry Seleznyov <selim013@gmail.com>" \
    org.opencontainers.image.title="phpBB" \
    org.opencontainers.image.description="Alpine Linux based phpBB Docker image" \
    org.opencontainers.image.source="https://github.com/selim13/docker-phpbb" \
    org.opencontainers.image.url="https://hub.docker.com/r/selim13/phpbb" \
    org.opencontainers.image.authors="Dmitry Seleznyov <selim013@gmail.com>" \
    org.opencontainers.image.version="${PHPBB_VERSION}"

WORKDIR /tmp

RUN curl -SL https://download.phpbb.com/pub/release/3.1/${PHPBB_VERSION}/phpBB-${PHPBB_VERSION}.tar.bz2 -o phpbb.tar.bz2 \
    && echo "${PHPBB_SHA256}  phpbb.tar.bz2" | sha256sum -c - \
    && tar -xjf phpbb.tar.bz2 \
    && mkdir /phpbb \
    && mkdir /phpbb/sqlite \
    && mv phpBB3 /phpbb/www \
    && rm -f phpbb.tar.bz2

COPY phpbb/config.php /phpbb/www

### Server
RUN mkdir -p /run/apache2 \
    && chown apache:apache /run/apache2

COPY apache2/httpd.conf /etc/apache2/
COPY apache2/conf.d/* /etc/apache2/conf.d/

COPY php5/php.ini /etc/php5/
COPY php5/php-cli.ini /etc/php5/
COPY php5/conf.d/* /etc/php5/conf.d/
# Alpine 3.6 doesn't create this symlink for PHP5 in favour of PHP7
RUN ln -s /usr/bin/php5 /usr/bin/php

COPY start.sh /usr/local/bin/

RUN chown -R apache:apache /phpbb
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
