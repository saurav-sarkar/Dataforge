declare module 'node-sql-parser' {
  interface AstifyOptions {
    database?: string
  }

  interface AST {
    type: string
    [key: string]: unknown
  }

  export class Parser {
    astify(sql: string, options?: AstifyOptions): AST | AST[]
    sqlify(ast: AST | AST[], options?: AstifyOptions): string
  }
}
