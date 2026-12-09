V=20261209

PREFIX = /usr

install:
	install -dm755 $(DESTDIR)$(PREFIX)/share/pacman/keyrings/
	install -m0644 artcraft.gpg artcraft-revoked $(DESTDIR)$(PREFIX)/share/pacman/keyrings/
	install -m0644 artcraft-trusted $(DESTDIR)$(PREFIX)/share/pacman/keyrings/artcraft-trusted

uninstall:
	rm -f $(DESTDIR)$(PREFIX)/share/pacman/keyrings/artcraft.gpg
	rm -f $(DESTDIR)$(PREFIX)/share/pacman/keyrings/artcraft-revoked
	rm -f $(DESTDIR)$(PREFIX)/share/pacman/keyrings/artcraft-trusted
	rmdir -p --ignore-fail-on-non-empty $(DESTDIR)$(PREFIX)/share/pacman/keyrings/
