export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[]

export type Database = {
  // Allows to automatically instantiate createClient with right options
  // instead of createClient<Database, { PostgrestVersion: 'XX' }>(URL, KEY)
  __InternalSupabase: {
    PostgrestVersion: "17.1"
  }
  public: {
    Tables: {
      canonical_products: {
        Row: {
          brand: string | null
          created_at: string
          gtin: string | null
          id: string
          name: string
          size_text: string | null
        }
        ComputedFields: never
        Insert: {
          brand?: string | null
          created_at?: string
          gtin?: string | null
          id?: string
          name: string
          size_text?: string | null
        }
        Update: {
          brand?: string | null
          created_at?: string
          gtin?: string | null
          id?: string
          name?: string
          size_text?: string | null
        }
        Relationships: []
      }
      collection_runs: {
        Row: {
          error_summary: string | null
          finished_at: string | null
          id: string
          observations_new: number
          observations_unchanged: number
          pages_attempted: number
          products_failed: number
          products_ok: number
          started_at: string
          status: string
          store_id: string
          trigger: string
        }
        ComputedFields: never
        Insert: {
          error_summary?: string | null
          finished_at?: string | null
          id?: string
          observations_new?: number
          observations_unchanged?: number
          pages_attempted?: number
          products_failed?: number
          products_ok?: number
          started_at?: string
          status?: string
          store_id: string
          trigger?: string
        }
        Update: {
          error_summary?: string | null
          finished_at?: string | null
          id?: string
          observations_new?: number
          observations_unchanged?: number
          pages_attempted?: number
          products_failed?: number
          products_ok?: number
          started_at?: string
          status?: string
          store_id?: string
          trigger?: string
        }
        Relationships: [
          {
            foreignKeyName: "collection_runs_store_id_fkey"
            columns: ["store_id"]
            isOneToOne: false
            referencedRelation: "stores"
            referencedColumns: ["id"]
          },
        ]
      }
      price_observations: {
        Row: {
          availability: string
          collected_at: string
          collection_status: string
          currency: string
          id: string
          last_confirmed_at: string
          list_price_fils: number | null
          price_fils: number
          run_id: string | null
          source_product_id: string
          source_url: string
        }
        ComputedFields: never
        Insert: {
          availability?: string
          collected_at?: string
          collection_status?: string
          currency?: string
          id?: string
          last_confirmed_at?: string
          list_price_fils?: number | null
          price_fils: number
          run_id?: string | null
          source_product_id: string
          source_url: string
        }
        Update: {
          availability?: string
          collected_at?: string
          collection_status?: string
          currency?: string
          id?: string
          last_confirmed_at?: string
          list_price_fils?: number | null
          price_fils?: number
          run_id?: string | null
          source_product_id?: string
          source_url?: string
        }
        Relationships: [
          {
            foreignKeyName: "price_observations_run_id_fkey"
            columns: ["run_id"]
            isOneToOne: false
            referencedRelation: "collection_runs"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "price_observations_source_product_id_fkey"
            columns: ["source_product_id"]
            isOneToOne: false
            referencedRelation: "source_products"
            referencedColumns: ["id"]
          },
        ]
      }
      source_health: {
        Row: {
          consecutive_failures: number
          last_attempt_at: string | null
          last_error: string | null
          last_success_at: string | null
          state: string
          store_id: string
          updated_at: string
        }
        ComputedFields: never
        Insert: {
          consecutive_failures?: number
          last_attempt_at?: string | null
          last_error?: string | null
          last_success_at?: string | null
          state?: string
          store_id: string
          updated_at?: string
        }
        Update: {
          consecutive_failures?: number
          last_attempt_at?: string | null
          last_error?: string | null
          last_success_at?: string | null
          state?: string
          store_id?: string
          updated_at?: string
        }
        Relationships: [
          {
            foreignKeyName: "source_health_store_id_fkey"
            columns: ["store_id"]
            isOneToOne: true
            referencedRelation: "stores"
            referencedColumns: ["id"]
          },
        ]
      }
      source_products: {
        Row: {
          brand: string | null
          canonical_product_id: string | null
          category: string | null
          first_seen_at: string
          gtin: string | null
          id: string
          image_url: string | null
          last_seen_at: string
          match_method: string | null
          name: string
          size_text: string | null
          source_sku: string | null
          source_url: string
          store_id: string
        }
        ComputedFields: never
        Insert: {
          brand?: string | null
          canonical_product_id?: string | null
          category?: string | null
          first_seen_at?: string
          gtin?: string | null
          id?: string
          image_url?: string | null
          last_seen_at?: string
          match_method?: string | null
          name: string
          size_text?: string | null
          source_sku?: string | null
          source_url: string
          store_id: string
        }
        Update: {
          brand?: string | null
          canonical_product_id?: string | null
          category?: string | null
          first_seen_at?: string
          gtin?: string | null
          id?: string
          image_url?: string | null
          last_seen_at?: string
          match_method?: string | null
          name?: string
          size_text?: string | null
          source_sku?: string | null
          source_url?: string
          store_id?: string
        }
        Relationships: [
          {
            foreignKeyName: "source_products_canonical_product_id_fkey"
            columns: ["canonical_product_id"]
            isOneToOne: false
            referencedRelation: "canonical_products"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "source_products_store_id_fkey"
            columns: ["store_id"]
            isOneToOne: false
            referencedRelation: "stores"
            referencedColumns: ["id"]
          },
        ]
      }
      stores: {
        Row: {
          adapter_status: string
          base_url: string
          created_at: string
          id: string
          name_ar: string
          name_en: string
          notes: string | null
        }
        ComputedFields: never
        Insert: {
          adapter_status?: string
          base_url: string
          created_at?: string
          id: string
          name_ar: string
          name_en: string
          notes?: string | null
        }
        Update: {
          adapter_status?: string
          base_url?: string
          created_at?: string
          id?: string
          name_ar?: string
          name_en?: string
          notes?: string | null
        }
        Relationships: []
      }
    }
    Views: {
      [_ in never]: never
    }
    Functions: {
      [_ in never]: never
    }
    Enums: {
      [_ in never]: never
    }
    CompositeTypes: {
      [_ in never]: never
    }
  }
}

type DatabaseWithoutInternals = Omit<Database, "__InternalSupabase">

type DefaultSchema = DatabaseWithoutInternals[Extract<keyof Database, "public">]

export type Tables<
  DefaultSchemaTableNameOrOptions extends
    | keyof (DefaultSchema["Tables"] & DefaultSchema["Views"])
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
        DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
      DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])[TableName] extends {
      Row: infer R
    }
    ? R
    : never
  : DefaultSchemaTableNameOrOptions extends keyof (DefaultSchema["Tables"] &
        DefaultSchema["Views"])
    ? (DefaultSchema["Tables"] &
        DefaultSchema["Views"])[DefaultSchemaTableNameOrOptions] extends {
        Row: infer R
      }
      ? R
      : never
    : never

export type TablesInsert<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Insert: infer I
    }
    ? I
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Insert: infer I
      }
      ? I
      : never
    : never

export type TablesUpdate<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Update: infer U
    }
    ? U
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Update: infer U
      }
      ? U
      : never
    : never

export type Enums<
  DefaultSchemaEnumNameOrOptions extends
    | keyof DefaultSchema["Enums"]
    | { schema: keyof DatabaseWithoutInternals },
  EnumName extends (DefaultSchemaEnumNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"]
    : never) = never,
> = DefaultSchemaEnumNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"][EnumName]
  : DefaultSchemaEnumNameOrOptions extends keyof DefaultSchema["Enums"]
    ? DefaultSchema["Enums"][DefaultSchemaEnumNameOrOptions]
    : never

export type CompositeTypes<
  PublicCompositeTypeNameOrOptions extends
    | keyof DefaultSchema["CompositeTypes"]
    | { schema: keyof DatabaseWithoutInternals },
  CompositeTypeName extends (PublicCompositeTypeNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"]
    : never) = never,
> = PublicCompositeTypeNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"][CompositeTypeName]
  : PublicCompositeTypeNameOrOptions extends keyof DefaultSchema["CompositeTypes"]
    ? DefaultSchema["CompositeTypes"][PublicCompositeTypeNameOrOptions]
    : never

export const Constants = {
  public: {
    Enums: {},
  },
} as const