import { Routes } from '@angular/router';
import { authGuard } from './auth/auth.guard';
import { ParticipanteList } from './components/participante-list/participante-list';
import { ParticipanteForm } from './components/participante-form/participante-form';
import { TorneoList } from './components/torneo-list/torneo-list';
import { TorneoForm } from './components/torneo-form/torneo-form';
import { TorneoDetail } from './components/torneo-detail/torneo-detail';
import { Ranking } from './components/ranking/ranking';
import { Login } from './components/login/login';
import { Registro } from './components/registro/registro';
import { ListaList } from './components/lista-list/lista-list';
import { ListaForm } from './components/lista-form/lista-form';
import { BatallaList } from './components/batalla-list/batalla-list';

export const routes: Routes = [
  { path: '', redirectTo: 'torneos', pathMatch: 'full' },
  { path: 'login', component: Login, title: 'Entrar · TK3 Cruzada' },
  { path: 'registro', component: Registro, title: 'Alistarse · TK3 Cruzada' },
  { path: 'participantes', component: ParticipanteList, title: 'Jugadores · TK3 Cruzada' },
  {
    path: 'participantes/nuevo',
    component: ParticipanteForm,
    canActivate: [authGuard],
    title: 'Nuevo jugador · TK3 Cruzada',
  },
  {
    path: 'participantes/:id/editar',
    component: ParticipanteForm,
    canActivate: [authGuard],
    title: 'Editar jugador · TK3 Cruzada',
  },
  { path: 'torneos', component: TorneoList, title: 'Torneos · TK3 Cruzada' },
  {
    path: 'torneos/nuevo',
    component: TorneoForm,
    canActivate: [authGuard],
    title: 'Convocar torneo · TK3 Cruzada',
  },
  { path: 'torneos/:id', component: TorneoDetail, title: 'Torneo · TK3 Cruzada' },
  {
    path: 'listas',
    component: ListaList,
    canActivate: [authGuard],
    title: 'Mis ejércitos · TK3 Cruzada',
  },
  {
    path: 'listas/nueva',
    component: ListaForm,
    canActivate: [authGuard],
    title: 'Nuevo ejército · TK3 Cruzada',
  },
  {
    path: 'listas/:id/editar',
    component: ListaForm,
    canActivate: [authGuard],
    title: 'Editar ejército · TK3 Cruzada',
  },
  {
    path: 'batallas',
    component: BatallaList,
    canActivate: [authGuard],
    title: 'Mesa de Guerra · TK3 Cruzada',
  },
  {
    path: 'batallas/:id',
    // Lazy: the battle page carries Three.js
    loadComponent: () => import('./components/batalla/batalla').then((m) => m.Batalla),
    title: 'Batalla · TK3 Cruzada',
  },
  { path: 'ranking', component: Ranking, title: 'Ranking · TK3 Cruzada' },
  { path: 'informes', redirectTo: 'ranking' },
  { path: '**', redirectTo: 'torneos' },
];
