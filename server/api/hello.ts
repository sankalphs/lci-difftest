import { greet } from '../utils/Greet'

export default defineEventHandler(() => ({ msg: greet('Ada') }))
