import { Routes } from '@angular/router';
import { authGuard } from './auth/auth.guard';
import { ParticipanteList } from './components/participante-list/participante-list';
import { ParticipanteForm } from './components/participante-form/participante-form';
import { TorneoList } from './components/torneo-list/torneo-list';
import { TorneoForm } from './components/torneo-form/torneo-form';
import { TorneoDetail } from './components/torneo-detail/torneo-detail';
import { Informes } from './components/informes/informes';
import { Login } from './components/login/login';
import { Partida } from './components/partida/partida';
import { Registro } from './components/registro/registro';
import { ListaList } from './components/lista-list/lista-list';
import { ListaForm } from './components/lista-form/lista-form';

export const routes: Routes = [
  { path: '', redirectTo: 'participantes', pathMatch: 'full' },
  { path: 'login', component: Login, title: 'Entrar · TK3' },
  { path: 'registro', component: Registro, title: 'Crear cuenta · TK3' },
  { path: 'participantes', component: ParticipanteList, title: 'Participantes · TK3' },
  {
    path: 'participantes/nuevo',
    component: ParticipanteForm,
    canActivate: [authGuard],
    title: 'Nuevo participante · TK3',
  },
  {
    path: 'participantes/:id/editar',
    component: ParticipanteForm,
    canActivate: [authGuard],
    title: 'Editar participante · TK3',
  },
  { path: 'torneos', component: TorneoList, title: 'Torneos · TK3' },
  {
    path: 'torneos/nuevo',
    component: TorneoForm,
    canActivate: [authGuard],
    title: 'Nuevo torneo · TK3',
  },
  { path: 'torneos/:id', component: TorneoDetail, title: 'Torneo · TK3' },
  { path: 'partidas/:id', component: Partida, title: 'Partida · TK3' },
  { path: 'listas', component: ListaList, canActivate: [authGuard], title: 'Mis listas · TK3' },
  {
    path: 'listas/nueva',
    component: ListaForm,
    canActivate: [authGuard],
    title: 'Nueva lista · TK3',
  },
  {
    path: 'listas/:id/editar',
    component: ListaForm,
    canActivate: [authGuard],
    title: 'Editar lista · TK3',
  },
  { path: 'informes', component: Informes, title: 'Informes · TK3' },
  { path: '**', redirectTo: 'participantes' },
];
