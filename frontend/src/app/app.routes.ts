import { Routes } from '@angular/router';
import { ParticipanteList } from './components/participante-list/participante-list';
import { ParticipanteForm } from './components/participante-form/participante-form';
import { TorneoList } from './components/torneo-list/torneo-list';
import { TorneoForm } from './components/torneo-form/torneo-form';
import { TorneoDetail } from './components/torneo-detail/torneo-detail';
import { Informes } from './components/informes/informes';

export const routes: Routes = [
  { path: '', redirectTo: 'participantes', pathMatch: 'full' },
  { path: 'participantes', component: ParticipanteList, title: 'Participantes · TK3' },
  { path: 'participantes/nuevo', component: ParticipanteForm, title: 'Nuevo participante · TK3' },
  {
    path: 'participantes/:id/editar',
    component: ParticipanteForm,
    title: 'Editar participante · TK3',
  },
  { path: 'torneos', component: TorneoList, title: 'Torneos · TK3' },
  { path: 'torneos/nuevo', component: TorneoForm, title: 'Nuevo torneo · TK3' },
  { path: 'torneos/:id', component: TorneoDetail, title: 'Torneo · TK3' },
  { path: 'informes', component: Informes, title: 'Informes · TK3' },
  { path: '**', redirectTo: 'participantes' },
];
