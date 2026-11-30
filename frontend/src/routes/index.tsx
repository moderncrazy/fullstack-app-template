import { createFileRoute } from '@tanstack/react-router'
import { StatusPage } from '../features/system/index'

export const Route = createFileRoute('/')({ component: StatusPage })
