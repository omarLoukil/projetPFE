# -*- coding: utf-8 -*-

from odoo import http, _
from odoo.http import request
import logging

_logger = logging.getLogger(__name__)


class AuthPortalController(http.Controller):

    @http.route('/', type='http', auth="public", website=True)
    def portal_homepage(self, **kw):
        """Page d'accueil du portail d'authentification"""
        return request.render('authentification_portal.portal_homepage', {
            'page_title': 'Portail d\'Authentification',
        })

    @http.route('/auth', type='http', auth="public", website=True)
    def auth_portal(self, **kw):
        """Page alternative du portail d'authentification"""
        return request.render('authentification_portal.portal_homepage', {
            'page_title': 'Choisissez votre type de connexion',
        })

    @http.route('/contact', type='http', auth="public", website=True)
    def contact_page(self, **kw):
        """Page de contact simple"""
        return request.render('authentification_portal.contact_page', {
            'page_title': 'Contactez-nous',
        })

    @http.route('/auth/signin', type='http', auth="public", website=True)
    def general_signin(self, **kw):
        """Page de connexion générale - redirige vers le portail"""
        return request.redirect('/auth')

    # Routes de redirection vers les modules d'authentification spécifiques
    @http.route('/auth/client', type='http', auth="public", website=True)
    def redirect_client_auth(self, **kw):
        """Redirige vers l'authentification client"""
        return request.redirect('/auth/client/login')

    @http.route('/auth/commercial', type='http', auth="public", website=True)
    def redirect_commercial_auth(self, **kw):
        """Redirige vers l'authentification commercial"""
        return request.redirect('/auth/commercial/login')

    @http.route('/auth/consultant', type='http', auth="public", website=True)
    def redirect_consultant_auth(self, **kw):
        """Redirige vers l'authentification consultant"""
        return request.redirect('/auth/consultant/login')

    # Routes d'inscription
    @http.route('/auth/client/signup', type='http', auth="public", website=True)
    def redirect_client_signup(self, **kw):
        """Redirige vers l'inscription client"""
        return request.redirect('/auth/client/register')

    @http.route('/auth/commercial/signup', type='http', auth="public", website=True)
    def redirect_commercial_signup(self, **kw):
        """Redirige vers l'inscription commercial"""
        return request.redirect('/auth/commercial/register')

    @http.route('/auth/consultant/signup', type='http', auth="public", website=True)
    def redirect_consultant_signup(self, **kw):
        """Redirige vers l'inscription consultant"""
        return request.redirect('/auth/consultant/register')
