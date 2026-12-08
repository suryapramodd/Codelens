import { Component } from 'react'
import { LogoMark } from './Brand'

export default class ErrorBoundary extends Component {
  state = { error: null }
  static getDerivedStateFromError(error) { return { error } }
  componentDidCatch(error, info) { console.error('CodeLens UI error:', error, info) }
  render() {
    if (!this.state.error) return this.props.children
    return <div className="fatal">
      <LogoMark size={44}/>
      <h1>Something went wrong</h1>
      <p>CodeLens hit an unexpected problem. Your saved reports are safe. Reloading usually fixes it.</p>
      <button className="btn btn-primary" onClick={() => window.location.reload()}>Reload page</button>
    </div>
  }
}
